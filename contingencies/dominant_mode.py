"""One-period EMT capture and a checked dominant Floquet mode for the pilot."""

from time import perf_counter

import numpy as np
from scipy import linalg, sparse
from scipy.sparse.linalg import eigs

from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_problem_factory import build_emt_problem
from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
from VeraGridEngine.Simulations.EMT.solvers.structural_compiled_solver import StructuralCompiledWarmupPolicy
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_consistent_tangent import (
    ProjectedEmtFloquetOperator,
    build_consistent_emt_tangent,
)
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_floquet_operator import EmtFloquetOperator
from VeraGridEngine.Simulations.SmallSignalStabilityEmt.small_signal_stability_emt_driver import (
    _capture_solver_jacobian,
)
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DynamicIntegrationMethod, EmtInitializationMethod, EmtSolverTypes, LogSeverity


def compute_dominant_mode(grid, pf_results, steps_per_period):
    """Use one integrated period for both EMT health and modal extraction."""
    period = 1 / grid.fBase
    h = period / steps_per_period
    options = EmtOptions(
        time_step=h, simulation_time=period, tolerance=1e-6,
        solver_type=EmtSolverTypes.StructuralCompiled,
        compiled_warmup_policy=StructuralCompiledWarmupPolicy.Off,
        integration_method=DynamicIntegrationMethod.DaeTrapezoidal,
        initialization_method=EmtInitializationMethod.Auto, verbose=0,
    )
    logger = Logger()
    started = perf_counter()
    problem = build_emt_problem(grid=grid, options=options, pf_results=pf_results,
                                pf_results_3ph=None, logger=logger)
    errors = [str(entry) for entry in logger.entries if entry.severity == LogSeverity.Error]
    if errors:
        raise RuntimeError('; '.join(errors))
    problem_ready = perf_counter()
    solver = build_emt_solver(options=options, problem=problem, t0=0.0, t_end=period, h=h,
                              method=options.integration_method, logger=logger)
    times, trajectory, derivatives, initialized, converged = solver.simulate()
    expected_times = h * np.arange(steps_per_period + 1)
    if (not initialized or not converged or times.shape != expected_times.shape
            or trajectory.shape[0] != times.size or derivatives.shape[0] != times.size
            or not np.allclose(times, expected_times, rtol=0, atol=1e-12)
            or not np.isfinite(trajectory).all() or not np.isfinite(derivatives).all()):
        raise RuntimeError('Invalid or incomplete EMT capture')
    captured = perf_counter()

    n_states = problem.get_states_number()
    states = trajectory[:, :n_states]
    delta = states[-1] - states[0]
    scale = np.maximum(1.0, np.max(np.abs(states), axis=0))
    for i, var in enumerate(problem.get_state_vars()):
        if 'theta' in var.name.lower():
            delta[i] = (delta[i] + np.pi) % (2 * np.pi) - np.pi
            scale[i] = 1.0
    closure = float(np.max(np.abs(delta) / scale))
    if closure > 1e-4:
        raise RuntimeError(f'EMT state cycle closure {closure:.3g} exceeds pilot tolerance')

    evaluator = problem.get_floquet_jacobian_evaluator(
        _capture_solver_jacobian(solver, options.solver_type, options.integration_method))
    parameters = np.array([param.value for param in problem.get_parameters_values()])
    n_events = problem.get_variable_parameter_number()
    tangent = build_consistent_emt_tangent(problem, trajectory, derivatives, times, h, evaluator, parameters, n_events)
    tangent_ready = perf_counter()
    full = EmtFloquetOperator(problem=problem, trajectory=trajectory, h=h, n_states=n_states,
                             method=options.integration_method, jac_evaluator=evaluator,
                             static_params=parameters, n_event_params=n_events, t_trajectory=times,
                             d_trajectory=derivatives, initial_tangent_derivative=tangent.initial_derivative_map)
    operator = ProjectedEmtFloquetOperator(full, tangent.basis)
    operator_ready = perf_counter()
    size = operator.shape[0]
    calls = 0

    def matvec(vector):
        nonlocal calls
        calls += 1
        return operator.matvec(vector)

    if size <= 20:
        values, vectors = linalg.eig(np.column_stack([matvec(column) for column in np.eye(size)]))
    else:
        measured = sparse.linalg.LinearOperator(operator.shape, matvec=matvec, dtype=operator.dtype)
        values, vectors = eigs(measured, k=1, ncv=min(size, 30), which='LM', tol=1e-8,
                               v0=np.random.default_rng(42).standard_normal(size))
    solved = perf_counter()
    eigensolve_applications = calls
    dominant = int(np.argmax(np.abs(values)))
    mu, vector = complex(values[dominant]), vectors[:, dominant]
    propagated = operator.matvec(vector.real) + 1j * operator.matvec(vector.imag)
    denominator = np.linalg.norm(propagated) + abs(mu) * np.linalg.norm(vector)
    relative_residual = float(np.linalg.norm(propagated - mu * vector) / max(denominator, 1e-300))
    if not np.isfinite(mu) or abs(mu) == 0 or not np.isfinite(relative_residual) or relative_residual > 1e-8:
        raise RuntimeError(f'Dominant Floquet mode failed residual validation: {relative_residual:.3g}')
    exponent = np.log(mu) / period
    return np.array([exponent]), {
        'problem_s': problem_ready - started, 'capture_s': captured - problem_ready,
        'tangent_s': tangent_ready - captured, 'operator_s': operator_ready - tangent_ready,
        'eigensolve_s': solved - operator_ready, 'eigensolve_applications': eigensolve_applications,
        'operator_applications': calls,
        'projected_dimension': size, 'cycle_closure': closure, 'relative_residual': relative_residual,
    }
