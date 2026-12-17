"""Build static IEEE 118-bus operating points for the contingency-paper review.

Four cases are produced from the same loaders so that every later study
(static N-1, EMT/Floquet) sees exactly the same network:

* ``nrel_raw``: the IEEE118busNREL.raw snapshot exactly as the paper used it
  (slack 65, PG = installed capacities, 50 Hz).
* ``nrel_rebalanced``: the same network and loads, with a balanced dispatch.
  Every unit is dispatched pro rata to its MBASE so that total generation
  matches load plus losses, every generator bus is a PV bus, and the slack
  moves to bus 69 (the slack of the standard IEEE 118 case).
* ``nrel_ree_dispatch``: the NREL network and loads with the balanced
  dispatch of its parent file IEEE118busREE_Winter_Solved_mod_PQ_91Loads.raw
  (28 units, 3793 MW, slack 65). The 26 units added in the NREL file run at
  0 MW as synchronous condensers; every generator bus is PV.
* ``ieee118_v2``: the repository's standard ``IEEE 118 Bus v2.raw`` (60 Hz,
  slack 69). Its MBASE is 100 MVA for every unit, so a rating is inferred
  from the dispatch and reactive limits for the machine-base EMT option.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

import numpy as np

HERE: Path = Path(__file__).resolve().parent
REPO_ROOT: Path = HERE.parent.parent
ENGINE_SRC: Path = REPO_ROOT / "VeraGrid_TenSyGrid" / "src"
for import_root in (ENGINE_SRC, REPO_ROOT):
    if str(import_root) not in sys.path:
        sys.path.insert(0, str(import_root))
    else:
        pass

import VeraGridEngine.api as vge  # noqa: E402
from VeraGridEngine.Devices.multi_circuit import MultiCircuit  # noqa: E402
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions  # noqa: E402
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults  # noqa: E402
from VeraGridEngine.enumerations import BusMode, GeneratorControlMode, SolverType  # noqa: E402

RAW_DIR: Path = REPO_ROOT / "stability_analysis" / "stability_analysis" / "data" / "raw"
NREL_RAW: Path = RAW_DIR / "IEEE118busNREL.raw"
REE_RAW: Path = RAW_DIR / "IEEE118busREE_Winter_Solved_mod_PQ_91Loads.raw"
V2_RAW: Path = REPO_ROOT / "VeraGrid_TenSyGrid" / "Grids_and_profiles" / "grids" / "IEEE 118 Bus v2.raw"
CASE_NAMES: List[str] = ["nrel_raw", "nrel_rebalanced", "nrel_ree_dispatch", "ieee118_v2"]
REE_SLACK_BUS: str = "65"
REBALANCED_SLACK_BUS: str = "69"
INITIAL_LOSS_FACTOR: float = 0.03
DISPATCH_CORRECTION_ROUNDS: int = 3
V2_MIN_RATING_MVA: float = 50.0
V2_RATING_MARGIN: float = 1.25


@dataclass
class PowerFlowSummary:
    """Headline numbers of one balanced power flow.

    :param label: Case label.
    :param converged: Whether Newton-Raphson converged.
    :param load_mw: Total active load in MW.
    :param generation_mw: Total generator active power in MW.
    :param losses_mw: Total active branch losses in MW.
    :param slack_bus: Code of the slack bus.
    :param slack_p_mw: Slack generator active power in MW.
    :param slack_q_mvar: Slack generator reactive power in MVAr.
    :param slack_qmax_mvar: Slack generator upper reactive limit in MVAr.
    :param q_violations: Generators outside their reactive limits (name -> MVAr).
    :param p_over_rating: Generators whose |P| exceeds their MBASE (name -> MW).
    :param vm_min: Minimum bus voltage magnitude (pu).
    :param vm_max: Maximum bus voltage magnitude (pu).
    :param max_loading: Largest branch flow |Sf| in MVA (RAW ratings are zero).
    """

    label: str
    converged: bool
    load_mw: float
    generation_mw: float
    losses_mw: float
    slack_bus: str
    slack_p_mw: float
    slack_q_mvar: float
    slack_qmax_mvar: float
    q_violations: Dict[str, float] = field(default_factory=dict)
    p_over_rating: Dict[str, float] = field(default_factory=dict)
    vm_min: float = float("nan")
    vm_max: float = float("nan")
    max_loading: float = float("nan")

    def to_text(self) -> str:
        """Return a readable multi-line description.

        :return: Text summary.
        """
        lines: List[str] = [
            f"[{self.label}] converged={self.converged}",
            f"  load={self.load_mw:.1f} MW  generation={self.generation_mw:.1f} MW  losses={self.losses_mw:.1f} MW",
            f"  slack bus {self.slack_bus}: P={self.slack_p_mw:.1f} MW  Q={self.slack_q_mvar:.1f} MVAr"
            f" (Qmax {self.slack_qmax_mvar:.1f})",
            f"  Vm range=[{self.vm_min:.4f}, {self.vm_max:.4f}]  max branch flow={self.max_loading:.1f} MVA",
            f"  generators outside Q limits: {len(self.q_violations)}  generators with |P| > MBASE: {len(self.p_over_rating)}",
        ]
        return "\n".join(lines)


def build_pf_options(control_q: bool) -> PowerFlowOptions:
    """Return the balanced power-flow options used throughout the study.

    :param control_q: Enforce generator reactive limits (PV -> PQ switching).
    :return: Power-flow options.
    """
    options: PowerFlowOptions = PowerFlowOptions(
        solver_type=SolverType.NR,
        retry_with_other_methods=False,
        tolerance=1.0e-8,
        max_iter=40,
        control_q=control_q,
        verbose=0,
    )
    return options


def find_bus(grid: MultiCircuit, code: str):
    """Return the bus whose PSS/E number is ``code``.

    :param grid: Circuit.
    :param code: PSS/E bus number as text.
    :return: The matching bus.
    """
    for bus in grid.buses:
        if str(bus.code).strip() == code:
            return bus
        else:
            pass
    raise KeyError(f"Bus {code} not found")


def slack_generator_index(grid: MultiCircuit) -> int:
    """Return the index of the first active generator on a slack bus.

    :param grid: Circuit.
    :return: Generator index, or -1 when the slack bus has no active unit.
    """
    for index, generator in enumerate(grid.generators):
        if generator.active and generator.bus.is_slack:
            return index
        else:
            pass
    return -1


def summarize_power_flow(label: str, grid: MultiCircuit, results: PowerFlowResults) -> PowerFlowSummary:
    """Collect the headline numbers of a solved balanced power flow.

    :param label: Case label.
    :param grid: Circuit that was solved.
    :param results: Its power-flow results.
    :return: Summary.
    """
    load_mw: float = 0.0
    for load in grid.loads:
        if load.active:
            load_mw += float(load.P)
        else:
            pass
    gen_p: np.ndarray = np.asarray(results.gen_p, dtype=float)
    gen_q: np.ndarray = np.asarray(results.gen_q, dtype=float)
    slack_index: int = slack_generator_index(grid)
    if slack_index >= 0:
        slack_bus: str = str(grid.generators[slack_index].bus.code)
        slack_p: float = float(gen_p[slack_index])
        slack_q: float = float(gen_q[slack_index])
        slack_qmax: float = float(grid.generators[slack_index].Qmax)
    else:
        slack_bus = "none"
        slack_p = float("nan")
        slack_q = float("nan")
        slack_qmax = float("nan")
    q_violations: Dict[str, float] = dict()
    p_over_rating: Dict[str, float] = dict()
    for index, generator in enumerate(grid.generators):
        if not generator.active:
            continue
        else:
            pass
        q_value: float = float(gen_q[index])
        if q_value > float(generator.Qmax) + 1.0e-3 or q_value < float(generator.Qmin) - 1.0e-3:
            q_violations[generator.name] = q_value
        else:
            pass
        if abs(float(gen_p[index])) > float(generator.Snom) + 1.0e-3:
            p_over_rating[generator.name] = float(gen_p[index])
        else:
            pass
    vm: np.ndarray = np.abs(np.asarray(results.voltage))
    # The RAW branch ratings are zero, so report the largest flow in MVA.
    loading: np.ndarray = np.abs(np.asarray(results.Sf))
    losses: np.ndarray = np.asarray(results.losses)
    summary: PowerFlowSummary = PowerFlowSummary(
        label=label,
        converged=bool(results.converged),
        load_mw=load_mw,
        generation_mw=float(np.sum(gen_p)),
        losses_mw=float(np.sum(losses.real)),
        slack_bus=slack_bus,
        slack_p_mw=slack_p,
        slack_q_mvar=slack_q,
        slack_qmax_mvar=slack_qmax,
        q_violations=q_violations,
        p_over_rating=p_over_rating,
        vm_min=float(np.min(vm)),
        vm_max=float(np.max(vm)),
        max_loading=float(np.max(loading)) if loading.size else float("nan"),
    )
    return summary


def set_slack_bus(grid: MultiCircuit, code: str) -> None:
    """Make ``code`` the only slack bus and every other generator bus PV.

    :param grid: Circuit to modify in place.
    :param code: PSS/E number of the new slack bus.
    :return: None.
    """
    new_slack = find_bus(grid, code)
    for bus in grid.buses:
        bus.is_slack = False
        bus.bus_type = BusMode.PQ_tpe
    for generator in grid.generators:
        generator.control_mode = GeneratorControlMode.V
        generator.bus.bus_type = BusMode.PV_tpe
    new_slack.is_slack = True
    new_slack.bus_type = BusMode.Slack_tpe


def dispatch_pro_rata(grid: MultiCircuit, total_mw: float) -> float:
    """Dispatch every active unit at the same fraction of its MBASE.

    :param grid: Circuit to modify in place.
    :param total_mw: Total active generation to distribute.
    :return: Common loading factor P/MBASE.
    """
    rating_total: float = 0.0
    for generator in grid.generators:
        if generator.active:
            rating_total += float(generator.Snom)
        else:
            pass
    loading_factor: float = total_mw / rating_total
    for generator in grid.generators:
        if generator.active:
            generator.P = loading_factor * float(generator.Snom)
            generator.Pmax = float(generator.Snom)
            generator.Pmin = 0.0
        else:
            pass
    return loading_factor


def rebalance_nrel(grid: MultiCircuit) -> float:
    """Turn the NREL snapshot into a balanced operating point.

    Loads, network and voltage set points are kept. The slack moves to bus 69,
    all generator buses become PV and every unit runs at the same P/MBASE.
    A few power flows correct the dispatch for the actual losses so that the
    slack unit ends near the common loading factor.

    :param grid: NREL circuit to modify in place.
    :return: Final common loading factor P/MBASE.
    """
    set_slack_bus(grid, REBALANCED_SLACK_BUS)
    load_mw: float = 0.0
    for load in grid.loads:
        if load.active:
            load_mw += float(load.P)
        else:
            pass
    target_mw: float = load_mw * (1.0 + INITIAL_LOSS_FACTOR)
    loading_factor: float = dispatch_pro_rata(grid, target_mw)
    for _ in range(DISPATCH_CORRECTION_ROUNDS):
        results: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=True))
        if not bool(results.converged):
            raise RuntimeError("Rebalanced NREL power flow did not converge")
        else:
            pass
        actual_generation: float = float(np.sum(np.asarray(results.gen_p, dtype=float)))
        target_mw = actual_generation
        loading_factor = dispatch_pro_rata(grid, target_mw)
    return loading_factor


def apply_ree_dispatch(grid: MultiCircuit) -> int:
    """Copy the active-power dispatch of the REE parent file onto the NREL grid.

    Units are matched by (bus number, machine id). NREL units absent from the
    REE file are set to 0 MW (synchronous condensers). Slack stays at bus 65,
    as in the REE file, and every generator bus becomes PV.

    :param grid: NREL circuit to modify in place.
    :return: Number of NREL units that received an REE set point.
    """
    ree_grid: MultiCircuit = vge.open_file(str(REE_RAW))
    ree_dispatch: Dict[str, float] = dict()
    for generator in ree_grid.generators:
        ree_dispatch[generator.name] = float(generator.P)
    set_slack_bus(grid, REE_SLACK_BUS)
    matched: int = 0
    for generator in grid.generators:
        generator.Pmax = float(generator.Snom)
        generator.Pmin = 0.0
        if generator.name in ree_dispatch:
            generator.P = ree_dispatch[generator.name]
            matched += 1
        else:
            generator.P = 0.0
    return matched


def assign_v2_ratings(grid: MultiCircuit) -> None:
    """Infer machine ratings for the v2 case, whose MBASE is 100 MVA everywhere.

    The rating is the largest of 1.25 x |PG|, the reactive-limit magnitudes and
    50 MVA. It is an assumption used only by the machine-base EMT option.

    :param grid: v2 circuit to modify in place.
    :return: None.
    """
    for generator in grid.generators:
        rating: float = max(V2_RATING_MARGIN * abs(float(generator.P)),
                            abs(float(generator.Qmax)),
                            abs(float(generator.Qmin)),
                            V2_MIN_RATING_MVA)
        generator.Snom = rating


def load_case(name: str) -> MultiCircuit:
    """Load one of the three study cases.

    :param name: One of ``CASE_NAMES``.
    :return: Circuit ready for a balanced power flow.
    """
    if name == "nrel_raw":
        grid: MultiCircuit = vge.open_file(str(NREL_RAW))
    elif name == "nrel_rebalanced":
        grid = vge.open_file(str(NREL_RAW))
        rebalance_nrel(grid)
    elif name == "nrel_ree_dispatch":
        grid = vge.open_file(str(NREL_RAW))
        apply_ree_dispatch(grid)
    elif name == "ieee118_v2":
        grid = vge.open_file(str(V2_RAW))
        assign_v2_ratings(grid)
    else:
        raise ValueError(f"Unknown case {name}; choose from {CASE_NAMES}")
    return grid
