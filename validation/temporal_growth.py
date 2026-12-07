"""Compare a Floquet mode with paired nonlinear EMT trajectories."""

import numpy as np
from scipy.sparse.linalg import splu


def project_initial_state(residual, jacobian, prediction, slope, indices, h):
    """Solve the nonlinear DAE at the initial phase with trapezoidal history.

    Setting the history to the prediction and its derivative history to
    ``-slope`` makes the initial derivative ``slope + 2/h*(x-prediction)``.
    The Newton correction can therefore adjust both states and slopes while
    enforcing the algebraic constraints at the original time.
    """
    state = prediction.copy()
    for iteration in range(8):
        value = residual(state, prediction, -slope)
        error = float(np.linalg.norm(value, ord=np.inf))
        if not np.isfinite(error):
            raise RuntimeError('Nonfinite initial DAE residual')
        if error <= 1e-8:
            derivative = slope + (2 / h) * (state[indices] - prediction[indices])
            return state, derivative, error, iteration
        state -= splu(jacobian(state, prediction, -slope).tocsc()).solve(value)
    raise RuntimeError(f'Initial DAE projection did not converge (residual {error:.3g})')


def assess_temporal_growth(problem, solver, captured, tangent, multiplier, mode, h, modal_residual):
    """Use central differences to suppress baseline drift and even nonlinear terms."""
    from VeraGridEngine.Simulations.SmallSignalStabilityEmt.emt_floquet_operator import (
        _differential_base_indices,
    )

    trajectory, derivatives, time, jac_eval, static_params, n_events = captured
    n_states = problem.get_states_number()
    indices = _differential_base_indices(problem)
    if not np.array_equal(indices, np.arange(n_states)) or time[0] != 0:
        raise ValueError('The experiment requires ordered state derivatives and a capture starting at zero')
    if tangent is None or abs(multiplier.imag) > 1e-9 or multiplier.real <= 1 or modal_residual > 1e-8:
        raise ValueError('The experiment requires a verified real, growing mode on the consistent DAE tangent')
    # Rotate away an arbitrary complex phase before checking that the mode is real.
    mode = mode * np.exp(-1j * np.angle(mode[np.argmax(np.abs(mode))]))
    if np.linalg.norm(mode.imag) > 1e-8 * np.linalg.norm(mode.real):
        raise ValueError('The dominant mode is not numerically real')
    direction = mode.real / np.max(np.abs(mode.real))
    slope_direction = tangent.initial_derivative_map @ direction

    initial = trajectory[0]
    slope = derivatives[0]
    runtime = problem.event_params_values.copy()
    at_start = problem.def_event_params_fn(runtime.copy(), float(time[0])) if n_events else runtime
    params = np.concatenate((at_start, static_params))
    buffer = solver.get_residual_buffer().copy()

    def residual(state, history, derivative_history):
        solver._residual_assembler.evaluate(state, params, history, derivative_history, h, history, buffer)
        return buffer.copy()

    def jacobian(state, history, derivative_history):
        return jac_eval(state, params, history, derivative_history, h, history)

    # Solve the linearized trapezoidal system to recover the algebraic component
    # of the mode. Its state component must match the selected tangent direction.
    rhs = np.zeros_like(initial)
    rhs[:n_states] = (2 / h) * direction - slope_direction
    full_direction = splu(jacobian(initial, initial, -slope).tocsc()).solve(rhs)
    tangent_error = float(np.linalg.norm(full_direction[:n_states] - direction) / np.linalg.norm(direction))
    if not np.isfinite(tangent_error) or tangent_error > 1e-5:
        raise RuntimeError(f'Initial tangent reconstruction error {tangent_error:.3g}')

    period = float(time[-1] - time[0])
    prediction = float(multiplier.real)
    results = []
    for amplitude in (1e-4, 5e-5):
        endpoints, starts, projection = [], [], []
        for sign in (1, -1):
            label = f'ε={sign * amplitude:+.1e}'
            print(f'temporal growth: projecting {label}', flush=True)
            seed = initial + sign * amplitude * full_direction
            guess_slope = slope + sign * amplitude * slope_direction
            state, derivative, error, iterations = project_initial_state(residual, jacobian, seed, guess_slope, indices, h)
            checked_error = float(np.linalg.norm(residual(state, state, -derivative), ord=np.inf))
            if not np.isfinite(checked_error) or checked_error > 1e-8:
                raise RuntimeError(f'Projected initial state fails DAE check: {checked_error:.3g}')
            projection.append({'sign': sign, 'initial_residual': checked_error,
                               'projection_residual': error, 'newton_iterations': iterations,
                               'state_correction_inf': float(np.max(np.abs(state[:n_states] - seed[:n_states])))})
            print(f'temporal growth: running {label}, initial DAE residual {checked_error:.3g}', flush=True)
            t, y, d, initialized, converged = solver.simulate(x0=state, dx0=derivative, params0=runtime)
            if not initialized or not converged or t.shape != time.shape or not np.allclose(t, time, rtol=0, atol=1e-12):
                raise RuntimeError(f'Incomplete nonlinear trajectory for {label}')
            if not np.isfinite(y).all() or not np.isfinite(d).all():
                raise RuntimeError(f'Nonfinite nonlinear trajectory for {label}')
            starts.append(y[0, :n_states].copy())
            endpoints.append(y[-1, :n_states].copy())

        start = (starts[0] - starts[1]) / (2 * amplitude)
        end = (endpoints[0] - endpoints[1]) / (2 * amplitude)
        # Compare in the same admissible coordinates as the projected Floquet map.
        start_coords = tangent.basis.T @ start
        end_coords = tangent.basis.T @ end
        mode_coords = tangent.basis.T @ direction
        initial_error = float(np.linalg.norm(start - direction) / np.linalg.norm(direction))
        if initial_error > 1e-2:
            raise RuntimeError(f'Paired perturbations moved away from the mode: {initial_error:.3g}')
        growth = float((mode_coords @ end_coords) / (mode_coords @ start_coords))
        if not np.isfinite(growth) or growth <= 0:
            raise RuntimeError(f'Nonpositive or nonfinite observed growth: {growth}')
        result = {
            'amplitude': amplitude, 'projection': projection,
            'initial_mode_error': initial_error,
            'observed_multiplier': growth,
            'observed_exponent_per_s': float(np.log(growth) / period),
            'relative_multiplier_error': abs(growth / prediction - 1),
            'relative_projected_vector_error': float(
                np.linalg.norm(end_coords - prediction * start_coords) / np.linalg.norm(prediction * start_coords)),
        }
        results.append(result)
        print(f'temporal growth: amplitude={amplitude:.1e}, observed μ={growth:.8f}, expected μ={prediction:.8f}', flush=True)

    return {'period_s': period, 'modal_multiplier': prediction,
            'modal_exponent_per_s': float(np.log(prediction) / period),
            'tangent_reconstruction_error': tangent_error, 'paired_runs': results}
