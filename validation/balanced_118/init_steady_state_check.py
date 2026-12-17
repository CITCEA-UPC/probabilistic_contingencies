"""Check that the EMT initialization of a 118 study case is a true periodic steady state.

The case is built exactly as in ``emt_floquet_study.py`` and simulated for several
fundamental periods without any disturbance. Per state group it reports:

* ``rate0``: largest |dx/dt| at t = 0 (scaled by max(1, |x|)). Only meaningful for the
  slow dq-frame states (machine, exciter, governor, PSS); network states are in the abc
  frame and oscillate at the fundamental frequency.
* ``drift1`` / ``driftN``: largest scaled change over the first and the last period,
  |x(kT) - x((k-1)T)|. A true steady state has both at solver-tolerance level; a decaying
  ``driftN << drift1`` means an inconsistent start that settles; ``driftN ~ drift1`` means a
  state that keeps moving (no equilibrium, e.g. a saturated limiter).

Usage::

    python init_steady_state_check.py --case nrel_ree_dispatch --machine-base mbase --q-limits --periods 10
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from case_builder import CASE_NAMES, build_pf_options, load_case
from emt_floquet_study import attach_emt_models, freeze_q_limited_generators, numbered_names
import VeraGridEngine.api as vge
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_problem_factory import build_emt_problem
from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
from VeraGridEngine.Simulations.EMT.solvers.structural_compiled_solver import StructuralCompiledWarmupPolicy
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicIntegrationMethod, EmtInitializationMethod, EmtSolverTypes

RESULTS_DIR: Path = Path(__file__).resolve().parent / "results"
STATE_GROUPS: List[Tuple[str, Tuple[str, ...]]] = [
    ("rotor (theta, omega)", ("theta_abs_", "omega_")),
    ("machine fluxes", ("psi_d_", "psi_q_", "psi_0_", "e_qp_", "e_dp_", "psi_pp_d_", "psi_pp_q_")),
    ("exciter", ("y_exciter", "Vf")),
    ("governor", ("y_gov",)),
    ("PSS", ("y_stabilizer",)),
    ("network (abc)", ("i_ser_", "q_f_", "q_t_", "iL_")),
]


def group_of(name: str) -> str:
    """Return the state group of a raw variable name.

    :param name: Variable name without occurrence tag.
    :return: Group label, ``other`` when no prefix matches.
    """
    for label, prefixes in STATE_GROUPS:
        for prefix in prefixes:
            if name.startswith(prefix):
                return label
            else:
                pass
    return "other"


def wrapped_difference(delta: np.ndarray, names: List[str]) -> np.ndarray:
    """Wrap angle differences into (-pi, pi].

    :param delta: State differences.
    :param names: Raw state names.
    :return: Differences with the rotor angles wrapped.
    """
    out: np.ndarray = delta.copy()
    for index, name in enumerate(names):
        if name.startswith("theta"):
            out[index] = (out[index] + np.pi) % (2.0 * np.pi) - np.pi
        else:
            pass
    return out


def prepare_grid(case_name: str, machine_base: str, q_limits: bool) -> Tuple[MultiCircuit, PowerFlowResults]:
    """Load, (optionally) freeze Q-limited units, solve and attach the EMT models.

    :param case_name: Study case.
    :param machine_base: ``system`` or ``mbase``.
    :param q_limits: Respect generator reactive limits.
    :return: Grid with models and its power flow.
    """
    grid: MultiCircuit = load_case(case_name)
    if q_limits:
        freeze_q_limited_generators(grid)
    else:
        pass
    pf_results: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=False))
    if not bool(pf_results.converged):
        raise RuntimeError("power flow did not converge")
    else:
        pass
    attach_emt_models(grid, machine_base)
    return grid, pf_results


def check(grid: MultiCircuit, pf_results: PowerFlowResults, periods: int, steps_per_period: int
          ) -> Dict[str, Dict[str, object]]:
    """Simulate ``periods`` undisturbed periods and summarize the drift by state group.

    :param grid: Grid with EMT models.
    :param pf_results: Its power flow.
    :param periods: Number of periods to simulate.
    :param steps_per_period: Trapezoidal steps per period.
    :return: Per-group metrics, each with the three worst states.
    """
    period: float = 1.0 / float(grid.fBase)
    h: float = period / steps_per_period
    options: EmtOptions = EmtOptions(
        time_step=h, simulation_time=periods * period, tolerance=1.0e-6,
        solver_type=EmtSolverTypes.StructuralCompiled,
        compiled_warmup_policy=StructuralCompiledWarmupPolicy.Off,
        integration_method=DynamicIntegrationMethod.DaeTrapezoidal,
        initialization_method=EmtInitializationMethod.Auto, verbose=0,
    )
    logger: Logger = Logger()
    started: float = time.perf_counter()
    problem = build_emt_problem(grid=grid, options=options, pf_results=pf_results, pf_results_3ph=None,
                                logger=logger)
    solver = build_emt_solver(options=options, problem=problem, t0=0.0, t_end=periods * period, h=h,
                              method=options.integration_method, logger=logger)
    times, trajectory, derivatives, initialized, converged = solver.simulate()
    print(f"  simulated {periods} periods in {time.perf_counter() - started:.0f} s "
          f"(initialized={initialized}, converged={converged})", flush=True)
    n_states: int = problem.get_states_number()
    raw_names: List[str] = [var.name for var in problem.get_state_vars()]
    tagged: List[str] = numbered_names(raw_names)
    states: np.ndarray = np.asarray(trajectory)[:, :n_states]
    scale: np.ndarray = np.maximum(1.0, np.max(np.abs(states), axis=0))
    for index, name in enumerate(raw_names):
        if name.startswith("theta"):
            scale[index] = 1.0
        else:
            pass
    rate0: np.ndarray = np.abs(np.asarray(derivatives)[0, :n_states]) / scale
    drift_first: np.ndarray = np.abs(wrapped_difference(states[steps_per_period] - states[0], raw_names)) / scale
    drift_last: np.ndarray = np.abs(wrapped_difference(states[-1] - states[-1 - steps_per_period], raw_names)) / scale
    groups: Dict[str, Dict[str, object]] = dict()
    labels: np.ndarray = np.array([group_of(name) for name in raw_names])
    for label in sorted(set(labels.tolist())):
        members: np.ndarray = np.flatnonzero(labels == label)
        worst: np.ndarray = members[np.argsort(-drift_last[members])[:3]]
        groups[label] = {
            "n": int(members.size),
            "rate0": float(np.max(rate0[members])),
            "drift1": float(np.max(drift_first[members])),
            "driftN": float(np.max(drift_last[members])),
            "worst_driftN": [(tagged[i], float(drift_last[i]), float(drift_first[i])) for i in worst],
        }
    return groups


def main() -> None:
    """Run the check and print/save a per-group table.

    :return: None.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", default="nrel_ree_dispatch", choices=CASE_NAMES)
    parser.add_argument("--machine-base", default="mbase", choices=["system", "mbase", "system_xd"])
    parser.add_argument("--q-limits", action="store_true")
    parser.add_argument("--periods", type=int, default=10)
    parser.add_argument("--steps-per-period", type=int, default=300)
    args = parser.parse_args()
    grid, pf_results = prepare_grid(args.case, args.machine_base, args.q_limits)
    groups: Dict[str, Dict[str, object]] = check(grid, pf_results, args.periods, args.steps_per_period)
    print(f"{'group':22s} {'n':>5s} {'rate0':>9s} {'drift1':>9s} {'driftN':>9s}  worst (driftN, drift1)")
    for label, metrics in groups.items():
        worst: str = ", ".join(f"{name} {last:.1e}/{first:.1e}" for name, last, first in metrics["worst_driftN"])
        print(f"{label:22s} {metrics['n']:5d} {metrics['rate0']:9.1e} {metrics['drift1']:9.1e} "
              f"{metrics['driftN']:9.1e}  {worst}")
    tag: str = f"{args.case}_{args.machine_base}{'_qlim' if args.q_limits else ''}"
    (RESULTS_DIR / f"init_check_{tag}.json").write_text(json.dumps(groups, indent=1))


if __name__ == "__main__":
    main()
