"""EMT/Floquet base-case and N-1 assessment of the IEEE 118-bus study cases.

The device models reproduce the contingency paper's ``attach_emt_models``
(github.com/CITCEA-UPC/probabilistic_contingencies, contingencies/contingency.py):
complete Sauer-Pai machine with governor, exciter and PSS; three-phase PI lines;
fixed transformer PI two-ports; floating-star RL loads; constant-reactance ZIP
shunts. One option is added:

``--machine-base system`` keeps the paper's setup: the template parameters are
read as per unit on the 100 MVA system base, and xd/ra/x0 come from the
generator's X1/R1/X0, which the RAW import leaves at 1e-20.

``--machine-base system_xd`` keeps the paper's template but gives every unit
ra = 0.0025, xd = 1.8 and x0 = 0.15 on the system base instead of 1e-20.

``--machine-base mbase`` gives every unit the STAMP SG data
(IEEE_118_FULL_data_sg_original.xlsx: Xd 1.8, Xd' 0.3, Xd'' 0.25, Xq 1.7,
Xq' 0.55, Xq'' 0.25, Xl 0.2, Rs 0.0025, Td0' 8, Td0'' 0.03, Tq0' 0.4,
Tq0'' 0.05, H 6.5 s, 5 % droop) on its own MBASE, converted to system base.

Usage::

    python emt_floquet_study.py --case nrel_ree_dispatch --machine-base mbase
    python emt_floquet_study.py --case nrel_raw --machine-base system --modes 6
    python emt_floquet_study.py --case nrel_ree_dispatch --machine-base mbase \
        --outages line:7 generator:12

Each run appends one row per assessed case to ``results/emt_floquet.csv``.
"""

from __future__ import annotations

import argparse
import csv
import sys
import threading
import traceback
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import linalg, sparse
from scipy.sparse.linalg import ArpackNoConvergence, eigs

from case_builder import CASE_NAMES, build_pf_options, load_case
from contingencies.transformer_model import get_transformer_pi_model
from static_study import island_count, set_element_active
import VeraGridEngine.api as vge
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_problem_factory import build_emt_problem
from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
from VeraGridEngine.Simulations.EMT.solvers.structural_compiled_solver import StructuralCompiledWarmupPolicy
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_consistent_tangent import (
    ProjectedEmtFloquetOperator,
    build_consistent_emt_tangent,
)
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_floquet_operator import EmtFloquetOperator
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_driver import (
    _capture_solver_jacobian,
)
from VeraGridEngine.Templates.Emt.generator_emt_type_template import get_complete_generator_template_emt
from VeraGridEngine.Templates.Emt.load_RLC_emt_template import get_shunt_rlc_combo_emt_template
from VeraGridEngine.Templates.Emt.load_zip_emt_template import get_load_ZIP_emt_template
from VeraGridEngine.Templates.Emt.pi_line_emt_template import get_pi_line_emt_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.bus_emt_template import get_bus_emt_template
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_emt_model
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import (
    GeneratorControlMode,
    DynamicIntegrationMethod,
    EmtInitializationMethod,
    EmtSolverTypes,
    LogSeverity,
    ShuntConnectionType,
)

RESULTS_CSV: Path = Path(__file__).resolve().parent / "results" / "emt_floquet.csv"
CLOSURE_TOLERANCE: float = 1.0e-4
RESIDUAL_TOLERANCE: float = 1.0e-8
STABLE_MAX_REAL_PART: float = 1.0e-3
MAX_ARNOLDI_RESTARTS: int = 150
DENSE_BLOCK: int = 64

# STAMP synchronous-machine data, per unit on the machine's own MBASE.
STAMP_RS: float = 0.0025
STAMP_XD: float = 1.8
STAMP_X0: float = 0.15
STAMP_MACHINE_REACTANCES: Dict[str, float] = {
    "xq": 1.7, "xdp": 0.3, "xqp": 0.55, "xdpp": 0.25, "xqpp": 0.25, "xl": 0.2,
}
STAMP_TIME_CONSTANTS: Dict[str, float] = {
    "Td0p": 8.0, "Td0pp": 0.03, "Tq0p": 0.4, "Tq0pp": 0.05,
}
STAMP_H: float = 6.5
STAMP_DROOP: float = 0.05


def collect_parameter_names(block: Block) -> set:
    """Return every parameter name in a block hierarchy.

    :param block: Root block.
    :return: Set of variable names found in event, mode and parameter stores.
    """
    names: set = set()
    for child in block.get_all_blocks():
        for variable in list(child.event_dict.keys()) + list(child.parameters.keys()):
            names.add(variable.name)
        for variable in child.mode_dict.keys():
            names.add(variable.name)
    return names


def set_required_parameter(block: Block, name: str, value: float) -> None:
    """Set a template parameter, failing loudly if the name does not exist.

    :param block: Root block of a device model.
    :param name: Parameter name.
    :param value: New value.
    :return: None.
    """
    if name in collect_parameter_names(block):
        block.set_parameter_in_model(var_name=name, new_value=value)
    else:
        raise KeyError(f"Parameter {name} not found in block {block.name}")


def apply_machine_base(generator: Any, model: Block, system_base: float) -> Dict[str, float]:
    """Give one generator the STAMP SG data on its own MBASE (converted to system base).

    :param generator: VeraGrid generator; ``Snom`` is its MBASE in MVA.
    :param model: Its complete EMT generator block.
    :param system_base: System MVA base.
    :return: The system-base values that were written.
    """
    ratio: float = system_base / float(generator.Snom)
    generator.R1 = STAMP_RS * ratio
    generator.X1 = STAMP_XD * ratio
    generator.X0 = STAMP_X0 * ratio
    written: Dict[str, float] = {"ra": generator.R1, "xd": generator.X1}
    for name, value in STAMP_MACHINE_REACTANCES.items():
        set_required_parameter(model, name, value * ratio)
        written[name] = value * ratio
    for name, value in STAMP_TIME_CONSTANTS.items():
        set_required_parameter(model, name, value)
        written[name] = value
    set_required_parameter(model, "H", STAMP_H / ratio)
    set_required_parameter(model, "K", (1.0 / STAMP_DROOP) / ratio)
    written["H"] = STAMP_H / ratio
    written["K"] = (1.0 / STAMP_DROOP) / ratio
    return written


def set_constant_reactance_zip(model: Block, var_factory: Any, shunt_b: float, system_base: float,
                               frequency: float) -> None:
    """Configure a ZIP template as the constant-reactance shunt the paper uses.

    :param model: ZIP block.
    :param var_factory: The grid's variable factory.
    :param shunt_b: Shunt susceptance in MVAr at 1 pu.
    :param system_base: System MVA base.
    :param frequency: Nominal frequency in Hz.
    :return: None.
    """
    model_name: str = model.name
    names: set = collect_parameter_names(model)
    coefficients: Dict[str, float] = {"a1": 0.0, "a2": 0.0, "a3": 0.0, "a4": 1.0, "a5": 0.0, "a6": 0.0}
    values: Dict[str, float] = dict(coefficients)
    values["omega"] = 2.0 * math.pi * frequency
    for phase in ("A", "B", "C"):
        values[f"P0_{phase}"] = 0.0
        values[f"Q0_{phase}"] = -shunt_b / system_base / 3.0
    mapped: Dict[str, Any] = dict()
    for variable in model.api_obj_mapping.values():
        if variable is not None:
            mapped[variable.name] = variable
        else:
            pass
    for base_name, value in values.items():
        suffixed: str = f"{base_name}_{model_name}"
        if base_name in names:
            model.set_parameter_in_model(var_name=base_name, new_value=value)
        elif suffixed in names:
            model.set_parameter_in_model(var_name=suffixed, new_value=value)
        elif base_name in mapped:
            model.event_dict[mapped[base_name]] = var_factory.add_const(value)
        elif suffixed in mapped:
            model.event_dict[mapped[suffixed]] = var_factory.add_const(value)
        else:
            raise KeyError(f"Parameter {base_name} not found in block {model_name}")


def attach_emt_models(grid: MultiCircuit, machine_base: str) -> List[Dict[str, float]]:
    """Attach the paper's EMT models to every active device.

    :param grid: Circuit with its outage already applied.
    :param machine_base: ``system`` (paper), ``system_xd`` (paper with ra/xd/x0 = STAMP values on the
        system base instead of 1e-20) or ``mbase`` (STAMP data on MBASE).
    :return: Per-generator record of the machine data used.
    """
    machine_records: List[Dict[str, float]] = list()
    for bus in grid.buses:
        get_bus_emt_template(grid, bus)
    for line in grid.lines:
        if line.active:
            model: Block = get_pi_line_emt_template(vf=grid.var_factory, phN=False, phA=True, phB=True, phC=True,
                                                    name=f"{line.name}", numerical_damping_conductance=0.0).block
            set_emt_model(device=line, model=model, var_factory=grid.var_factory)
        else:
            pass
    for index, generator in enumerate(grid.generators):
        if generator.active:
            model = get_complete_generator_template_emt(vf=grid.var_factory, name=f"gen_{index}").block
            if machine_base == "mbase":
                record: Dict[str, float] = apply_machine_base(generator, model, float(grid.Sbase))
            elif machine_base == "system":
                record = {"ra": float(generator.R1), "xd": float(generator.X1)}
            elif machine_base == "system_xd":
                # Paper template on the system base, with only the missing armature data filled in.
                generator.R1 = STAMP_RS
                generator.X1 = STAMP_XD
                generator.X0 = STAMP_X0
                record = {"ra": float(generator.R1), "xd": float(generator.X1)}
            else:
                raise ValueError(f"Unknown machine base option {machine_base}")
            record["mbase_mva"] = float(generator.Snom)
            record["p_mw"] = float(generator.P)
            machine_records.append(record)
            set_emt_model(device=generator, model=model, var_factory=grid.var_factory)
        else:
            pass
    for transformer in grid.transformers2w:
        if transformer.active:
            set_emt_model(device=transformer, model=get_transformer_pi_model(grid, transformer),
                          var_factory=grid.var_factory)
        else:
            pass
    for load in grid.loads:
        if load.active:
            model = get_shunt_rlc_combo_emt_template(
                vf=grid.var_factory, include_r=True, include_l=abs(load.Q) > 1.0e-15, include_c=False,
                phA=True, phB=True, phC=True, connection_type=ShuntConnectionType.FloatingStar,
                name=f"{load.name}_RL_emt").block
            set_emt_model(device=load, model=model, var_factory=grid.var_factory)
        else:
            pass
    for shunt in grid.shunts:
        if shunt.active:
            model = get_load_ZIP_emt_template(vf=grid.var_factory, phA=True, phB=True, phC=True,
                                              connection_type=None, name=f"emt_{shunt.name}",
                                              conventional_three_phase_base=True).block
            set_constant_reactance_zip(model, grid.var_factory, float(shunt.B), float(grid.Sbase), float(grid.fBase))
            set_emt_model(device=shunt, model=model, var_factory=grid.var_factory)
        else:
            pass
    return machine_records


def numbered_names(names: List[str]) -> List[str]:
    """Tag repeated variable names with their occurrence number (``Vf#12`` is the 13th ``Vf``).

    Device templates reuse local names, so the occurrence number identifies the device
    in model order (generators: order of ``grid.generators``).

    :param names: Raw variable names.
    :return: Unique names.
    """
    seen: Dict[str, int] = dict()
    numbered: List[str] = list()
    for name in names:
        count: int = seen.get(name, 0)
        seen[name] = count + 1
        numbered.append(f"{name}#{count}")
    return numbered


def full_block_apply(full: EmtFloquetOperator, block: np.ndarray) -> np.ndarray:
    """Propagate several state perturbations through one period at once (trapezoidal only).

    Same recursion as ``EmtFloquetOperator._matvec`` with a matrix of right-hand
    sides, so each cached SuperLU factor is used once per step for all columns.

    :param full: Period map with cached LU factors.
    :param block: State perturbations, shape (n_states, p).
    :return: Their images after one period, shape (n_states, p).
    """
    if full.method != DynamicIntegrationMethod.DaeTrapezoidal:
        raise ValueError("block propagation is only written for the trapezoidal rule")
    else:
        pass
    n_states: int = int(full.n_states)
    previous: np.ndarray = np.zeros((int(full.n_total), int(block.shape[1])))
    previous[:n_states, :] = block
    eta: np.ndarray = full.h * np.asarray(full.initial_tangent_derivative @ block)
    valid: np.ndarray = np.flatnonzero(full.diff_base_indices >= 0)
    base: np.ndarray = full.diff_base_indices[valid]
    current: np.ndarray = previous
    for step, lu in enumerate(full.lu_solvers):
        rhs: np.ndarray = ((2.0 / full.h) * (full.mass_state_matrices[step] @ previous[:n_states, :])
                           + (1.0 / full.h) * (full.mass_derivative_matrices[step] @ eta))
        current = lu.solve(np.asfortranarray(rhs))
        eta[valid, :] = 2.0 * (current[base, :] - previous[base, :]) - eta[valid, :]
        previous = current
    return current[:n_states, :]


def projected_block_apply(operator: ProjectedEmtFloquetOperator, full: EmtFloquetOperator,
                          block: np.ndarray) -> np.ndarray:
    """Apply the projected period map to a block of vectors.

    :param operator: Projected operator (provides the constraint basis).
    :param full: Full period map with cached LU factors.
    :param block: Vectors in projected coordinates, shape (m, p).
    :return: Images in projected coordinates.
    """
    return operator.basis.T @ full_block_apply(full, operator.basis @ block)


def dense_monodromy(operator: ProjectedEmtFloquetOperator, full: EmtFloquetOperator, started: float) -> np.ndarray:
    """Assemble the whole projected period map, ``DENSE_BLOCK`` columns per propagation.

    :param operator: Projected operator.
    :param full: Full operator.
    :param started: perf_counter reference for progress messages.
    :return: Dense monodromy matrix in projected coordinates.
    """
    size: int = int(operator.shape[0])
    monodromy: np.ndarray = np.empty((size, size))
    for first in range(0, size, DENSE_BLOCK):
        last: int = min(size, first + DENSE_BLOCK)
        unit: np.ndarray = np.zeros((size, last - first))
        unit[np.arange(first, last), np.arange(last - first)] = 1.0
        monodromy[:, first:last] = projected_block_apply(operator, full, unit)
        print(f"    {last}/{size} columns, {time.perf_counter() - started:.0f} s", flush=True)
    return monodromy


def finish_modes(result: Dict[str, Any], values: np.ndarray, residuals: List[float], period: float, size: int,
                 n_modes: int, started: float) -> Dict[str, Any]:
    """Store the leading exponents (largest real part first) in the result.

    :param result: Diagnostics dictionary to complete.
    :param values: Multipliers.
    :param residuals: Relative residual of each multiplier.
    :param period: Fundamental period (s).
    :param size: Projected dimension.
    :param n_modes: Exponents to keep.
    :param started: perf_counter reference.
    :return: The completed result.
    """
    nonzero: np.ndarray = np.abs(values) > 0.0
    exponents: np.ndarray = np.log(values[nonzero].astype(complex)) / period
    kept_residuals: np.ndarray = np.asarray(residuals)[nonzero]
    order: np.ndarray = np.argsort(-exponents.real)[:n_modes]
    result["projected_dimension"] = size
    result["exponents"] = [[float(exponents[i].real), float(exponents[i].imag)] for i in order]
    result["residuals"] = [float(kept_residuals[i]) for i in order]
    result["max_real"] = float(exponents[order[0]].real) if order.size else float("nan")
    result["n_unstable"] = int(np.count_nonzero(exponents.real > STABLE_MAX_REAL_PART))
    result["seconds"] = time.perf_counter() - started
    return result


def build_floquet_operator(grid: MultiCircuit, pf_results: PowerFlowResults, steps_per_period: int,
                           started: float) -> Tuple[ProjectedEmtFloquetOperator, EmtFloquetOperator, float,
                                                    Dict[str, Any]]:
    """Build the EMT problem, capture one period and assemble the projected period map.

    :param grid: Circuit with EMT models attached.
    :param pf_results: Converged power flow used for initialization.
    :param steps_per_period: Trapezoidal steps per fundamental period.
    :param started: perf_counter reference used in the progress messages.
    :return: Projected operator, full operator, period (s) and the closure diagnostics.
    """
    period: float = 1.0 / float(grid.fBase)
    h: float = period / steps_per_period
    options: EmtOptions = EmtOptions(
        time_step=h, simulation_time=period, tolerance=1.0e-6,
        solver_type=EmtSolverTypes.StructuralCompiled,
        compiled_warmup_policy=StructuralCompiledWarmupPolicy.Off,
        integration_method=DynamicIntegrationMethod.DaeTrapezoidal,
        initialization_method=EmtInitializationMethod.Auto, verbose=0,
    )
    logger: Logger = Logger()
    print("  building EMT problem", flush=True)
    problem = build_emt_problem(grid=grid, options=options, pf_results=pf_results, pf_results_3ph=None,
                                logger=logger)
    errors: List[str] = [str(entry) for entry in logger.entries if entry.severity == LogSeverity.Error]
    if errors:
        raise RuntimeError("; ".join(errors))
    else:
        pass
    print(f"  problem built after {time.perf_counter() - started:.1f} s; building solver", flush=True)
    solver = build_emt_solver(options=options, problem=problem, t0=0.0, t_end=period, h=h,
                              method=options.integration_method, logger=logger)
    print(f"  solver ready after {time.perf_counter() - started:.1f} s; capturing one period", flush=True)
    times, trajectory, derivatives, initialized, converged = solver.simulate()
    if not (initialized and converged and np.isfinite(trajectory).all()):
        raise RuntimeError(f"EMT capture failed (initialized={initialized}, converged={converged})")
    else:
        pass
    n_states: int = problem.get_states_number()
    states: np.ndarray = trajectory[:, :n_states]
    delta: np.ndarray = states[-1] - states[0]
    scale: np.ndarray = np.maximum(1.0, np.max(np.abs(states), axis=0))
    state_names: List[str] = numbered_names([var.name for var in problem.get_state_vars()])
    for index, name in enumerate(state_names):
        if "theta" in name.lower():
            delta[index] = (delta[index] + np.pi) % (2.0 * np.pi) - np.pi
            scale[index] = 1.0
        else:
            pass
    scaled: np.ndarray = np.abs(delta) / scale
    closure: float = float(np.max(scaled))
    worst: List[Tuple[str, float]] = [(state_names[i], float(scaled[i])) for i in np.argsort(-scaled)[:8]]
    result: Dict[str, Any] = {"n_states": n_states, "closure": closure, "worst_closure": worst,
                              "periodic": closure <= CLOSURE_TOLERANCE}
    print(f"  capture done after {time.perf_counter() - started:.1f} s: {n_states} states, "
          f"closure {closure:.3e}, worst {worst[:3]}", flush=True)
    evaluator = problem.get_floquet_jacobian_evaluator(
        _capture_solver_jacobian(solver, options.solver_type, options.integration_method))
    parameters: np.ndarray = np.array([param.value for param in problem.get_parameters_values()])
    n_events: int = problem.get_variable_parameter_number()
    tangent = build_consistent_emt_tangent(problem, trajectory, derivatives, times, h, evaluator,
                                           parameters, n_events)
    full = EmtFloquetOperator(problem=problem, trajectory=trajectory, h=h, n_states=n_states,
                              method=options.integration_method, jac_evaluator=evaluator,
                              static_params=parameters, n_event_params=n_events, t_trajectory=times,
                              d_trajectory=derivatives,
                              initial_tangent_derivative=tangent.initial_derivative_map)
    operator = ProjectedEmtFloquetOperator(full, tangent.basis)
    return operator, full, period, result


def floquet_modes(grid: MultiCircuit, pf_results: PowerFlowResults, steps_per_period: int,
                  n_modes: int, eig_method: str = "dense") -> Dict[str, Any]:
    """Capture one period, check its closure and compute the leading Floquet exponents.

    :param grid: Circuit with EMT models attached.
    :param pf_results: Converged balanced power flow.
    :param steps_per_period: Trapezoidal steps per fundamental period.
    :param n_modes: Number of exponents to report.
    :param eig_method: ``dense`` (whole period map, exact) or ``arpack`` (largest-magnitude multipliers).
    :return: Diagnostics and exponents.
    """
    started: float = time.perf_counter()
    operator, full, period, result = build_floquet_operator(grid, pf_results, steps_per_period, started)
    size: int = int(operator.shape[0])
    k: int = min(n_modes, size - 2)
    print(f"  projected operator {size} x {size} ready after {time.perf_counter() - started:.1f} s", flush=True)
    result["eig_method"] = eig_method
    result["steps_per_period"] = steps_per_period
    if eig_method == "dense":
        monodromy: np.ndarray = dense_monodromy(operator, full, started)
        dense_values, dense_vectors = linalg.eig(monodromy)
        dense_residuals: List[float] = [
            float(np.linalg.norm(monodromy @ dense_vectors[:, i] - dense_values[i] * dense_vectors[:, i])
                  / max(abs(dense_values[i]) * np.linalg.norm(dense_vectors[:, i]), 1.0e-300))
            for i in range(dense_values.size)]
        print(f"  dense spectrum done after {time.perf_counter() - started:.1f} s", flush=True)
        return finish_modes(result, dense_values, dense_residuals, period, size, n_modes, started)
    else:
        pass
    counter: List[int] = [0]

    def counted_matvec(vector: np.ndarray) -> np.ndarray:
        """Apply the period map and report progress every 100 applications.

        :param vector: Perturbation in the projected space.
        :return: Its image after one period.
        """
        counter[0] += 1
        if counter[0] % 100 == 0:
            print(f"    {counter[0]} operator applications, {time.perf_counter() - started:.0f} s", flush=True)
        else:
            pass
        return operator.matvec(vector)

    linear_operator = sparse.linalg.LinearOperator(operator.shape, matvec=counted_matvec, dtype=operator.dtype)
    try:
        values, vectors = eigs(linear_operator, k=k, ncv=min(size, max(2 * k + 1, 30)), which="LM", tol=1.0e-8,
                               maxiter=MAX_ARNOLDI_RESTARTS, v0=np.random.default_rng(42).standard_normal(size))
        result["arnoldi_converged"] = True
    except ArpackNoConvergence as exc:
        # Keep whatever Ritz pairs converged; their residuals are checked below.
        values, vectors = exc.eigenvalues, exc.eigenvectors
        result["arnoldi_converged"] = False
        print(f"  ARPACK stopped after {MAX_ARNOLDI_RESTARTS} restarts with {values.size} converged pairs",
              flush=True)
    if values.size == 0:
        result["max_real"] = float("nan")
        result["exponents"] = list()
        result["residuals"] = list()
        result["seconds"] = time.perf_counter() - started
        return result
    else:
        pass
    residuals: List[float] = list()
    for column in range(values.size):
        vector: np.ndarray = vectors[:, column]
        propagated: np.ndarray = operator.matvec(vector.real) + 1j * operator.matvec(vector.imag)
        denominator: float = float(np.linalg.norm(propagated) + abs(values[column]) * np.linalg.norm(vector))
        residuals.append(float(np.linalg.norm(propagated - values[column] * vector) / max(denominator, 1.0e-300)))
    exponents: np.ndarray = np.log(values.astype(complex)) / period
    order: np.ndarray = np.argsort(-exponents.real)
    result["projected_dimension"] = size
    result["exponents"] = [[float(exponents[i].real), float(exponents[i].imag)] for i in order]
    result["residuals"] = [residuals[i] for i in order]
    result["max_real"] = float(exponents[order[0]].real)
    result["seconds"] = time.perf_counter() - started
    return result


def report_stack_forever(thread_id: int, interval: float) -> None:
    """Print the innermost Python frames of one thread at a fixed interval.

    :param thread_id: Identifier of the thread to sample.
    :param interval: Seconds between samples.
    :return: None (runs until the process exits).
    """
    while True:
        time.sleep(interval)
        frame = sys._current_frames().get(thread_id)
        if frame is not None:
            frames = traceback.extract_stack(frame)[-6:]
            print("  [stack] " + " <- ".join(f"{Path(f.filename).name}:{f.lineno}:{f.name}"
                                             for f in reversed(frames)), flush=True)
        else:
            pass


def start_stack_reporter(thread_id: int, interval: float) -> None:
    """Start a daemon thread that reports where the main thread is.

    :param thread_id: Identifier of the thread to sample.
    :param interval: Seconds between samples.
    :return: None.
    """
    reporter = threading.Thread(target=report_stack_forever, args=(thread_id, interval), daemon=True)
    reporter.start()


def parse_outage(spec: str) -> Tuple[str, int]:
    """Parse ``kind:index`` into its parts.

    :param spec: e.g. ``line:7``.
    :return: (kind, index).
    """
    kind, index_text = spec.split(":")
    return kind, int(index_text)


def freeze_q_limited_generators(grid: MultiCircuit) -> List[str]:
    """Solve with reactive limits and turn every unit that hits a limit into a fixed-Q unit.

    A unit pinned at Qmax/Qmin by the limited power flow, or left off its voltage set point,
    keeps that Q as its set point and stops regulating voltage, so a plain power flow
    afterwards reproduces the limited solution.

    :param grid: Circuit to modify in place.
    :return: Names of the frozen units.
    """
    limited: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=True))
    if not bool(limited.converged):
        raise RuntimeError("Q-limited power flow did not converge")
    else:
        pass
    frozen: List[str] = list()
    bus_index: Dict[Any, int] = {bus: i for i, bus in enumerate(grid.buses)}
    for index, generator in enumerate(grid.generators):
        q_value: float = float(limited.gen_q[index])
        at_upper: bool = q_value >= float(generator.Qmax) - 1.0e-3
        at_lower: bool = q_value <= float(generator.Qmin) + 1.0e-3
        # A unit that touched a limit during the iterations can end inside its band but still off
        # its voltage set point; it is not regulating either, so it is frozen too.
        off_setpoint: bool = abs(abs(complex(limited.voltage[bus_index[generator.bus]]))
                                 - float(generator.Vset)) > 1.0e-4
        if generator.active and not generator.bus.is_slack and (at_upper or at_lower or off_setpoint):
            generator.Q = q_value
            generator.control_mode = GeneratorControlMode.Q
            frozen.append(generator.name)
        else:
            pass
    return frozen


def assess(case_name: str, machine_base: str, outage: str, steps_per_period: int, n_modes: int,
           q_limits: bool = False, eig_method: str = "dense") -> Dict[str, Any]:
    """Run PF and EMT/Floquet for one case and optional single outage.

    :param case_name: One of ``CASE_NAMES``.
    :param machine_base: ``system`` or ``mbase``.
    :param outage: ``base`` or ``kind:index``.
    :param steps_per_period: Steps per period.
    :param n_modes: Modes to compute.
    :param q_limits: Enforce generator reactive limits in the initializing power flow.
    :param eig_method: ``dense`` or ``arpack``.
    :return: Result record.
    """
    grid: MultiCircuit = load_case(case_name)
    record: Dict[str, Any] = {"case": case_name, "machine_base": machine_base, "outage": outage,
                              "frequency_hz": float(grid.fBase)}
    if outage != "base":
        kind, index = parse_outage(outage)
        set_element_active(grid, kind, index, False)
    else:
        pass
    record["islands"] = island_count(grid)
    if record["islands"] > 1:
        record["status"] = "islanding"
        return record
    else:
        pass
    record["q_limits"] = q_limits
    if q_limits:
        record["q_limited_generators"] = freeze_q_limited_generators(grid)
    else:
        pass
    # The EMT initialization reads the PV set points, so Q-limited units are frozen as PQ above
    # and the initializing power flow itself never switches bus types.
    pf_results: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=False))
    record["pf_converged"] = bool(pf_results.converged)
    if not record["pf_converged"]:
        record["status"] = "pf_not_converged"
        return record
    else:
        pass
    print(f"  power flow converged; attaching EMT models", flush=True)
    machine_records: List[Dict[str, float]] = attach_emt_models(grid, machine_base)
    record["xd_range"] = [min(m["xd"] for m in machine_records), max(m["xd"] for m in machine_records)]
    try:
        modal: Dict[str, Any] = floquet_modes(grid, pf_results, steps_per_period, n_modes, eig_method)
    except Exception as exc:
        record["status"] = f"emt_error: {type(exc).__name__}: {exc}"
        return record
    record.update(modal)
    if not modal["periodic"]:
        record["status"] = "not_periodic"
    elif not math.isfinite(modal["max_real"]):
        record["status"] = "modes_unresolved"
    elif modal["max_real"] > STABLE_MAX_REAL_PART:
        record["status"] = "unstable"
    else:
        record["status"] = "stable"
    return record


def append_record(record: Dict[str, Any]) -> None:
    """Append one result to the shared CSV.

    :param record: Result record.
    :return: None.
    """
    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    new_file: bool = not RESULTS_CSV.exists()
    with RESULTS_CSV.open("a", newline="") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(["case", "machine_base", "outage", "status", "max_real", "closure", "seconds", "json"])
        else:
            pass
        writer.writerow([record.get("case"), record.get("machine_base"), record.get("outage"),
                         record.get("status"), record.get("max_real", ""), record.get("closure", ""),
                         record.get("seconds", ""), json.dumps(record)])


def main() -> None:
    """Parse arguments and run the requested assessments.

    :return: None.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", required=True, choices=CASE_NAMES)
    parser.add_argument("--machine-base", default="mbase", choices=["system", "system_xd", "mbase"])
    parser.add_argument("--outages", nargs="*", default=list(), help="kind:index, e.g. line:7 generator:3")
    parser.add_argument("--no-base", action="store_true", help="Skip the intact base case")
    parser.add_argument("--steps-per-period", type=int, default=300)
    parser.add_argument("--eig-method", default="dense", choices=["dense", "arpack"],
                        help="dense: whole period map in blocks (exact); arpack: Krylov, largest multipliers")
    parser.add_argument("--modes", type=int, default=3)
    parser.add_argument("--q-limits", action="store_true",
                        help="Enforce generator Q limits in the initializing power flow (paper: off)")
    args = parser.parse_args()
    start_stack_reporter(threading.main_thread().ident, 180.0)
    outages: List[str] = list() if args.no_base else ["base"]
    outages.extend(args.outages)
    for outage in outages:
        record: Dict[str, Any] = assess(args.case, args.machine_base, outage, args.steps_per_period, args.modes,
                                        args.q_limits, args.eig_method)
        append_record(record)
        print(f"{args.case} {args.machine_base} {outage}: {record.get('status')} "
              f"max Re={record.get('max_real', float('nan'))} closure={record.get('closure', float('nan'))}",
              flush=True)
        if "exponents" in record:
            for (real, imag), residual in zip(record["exponents"], record["residuals"]):
                print(f"    {real:+.4f} {imag:+.3f}j rad/s  ({abs(imag) / (2 * math.pi):.3f} Hz)  res={residual:.1e}")
        else:
            pass


if __name__ == "__main__":
    main()
