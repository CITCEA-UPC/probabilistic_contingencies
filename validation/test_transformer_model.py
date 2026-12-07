"""Motor-dependent tests: compare the adapter with the static two-port oracle."""
import math

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Topology.admittance_matrices import compute_admittances
from contingencies.transformer_model import get_transformer_pi_model


def frequency_response(model, voltages, omega):
    variables = model.state_vars + model.algebraic_vars
    equations = [-eq for eq in model.state_eqs] + model.algebraic_eqs
    bindings = {var.uid: 0j for var in variables + model.in_vars}
    matrix = np.empty((len(equations), len(variables)), dtype=complex)
    for col, var in enumerate(variables):
        bindings[var.uid] = 1.0
        matrix[:, col] = [eq.eval_uid(bindings) for eq in equations]
        bindings[var.uid] = 0j
    for k in range(len(model.state_vars)):
        matrix[k, k] += 1j * omega
    bindings.update({var.uid: complex(value) for var, value in zip(model.in_vars, voltages)})
    forcing = np.array([eq.eval_uid(bindings) for eq in equations], dtype=complex)
    solution = np.linalg.solve(matrix, -forcing)
    return {var.uid: value for var, value in zip(variables, solution)}


@pytest.mark.parametrize('tap', [.9, 1., 1.1])
@pytest.mark.parametrize('susceptance', [-.4, 0., 1.162])
@pytest.mark.parametrize('conductance', [0., .012])
@pytest.mark.parametrize('frequency', [50., 60.])
@pytest.mark.parametrize('nonunit_virtual', [False, True])
def test_currents_powers_and_periodic_seed_match_static_oracle(
        tap, susceptance, conductance, frequency, nonunit_virtual):
    grid = MultiCircuit(Sbase=100, fbase=frequency)
    source = grid.add_bus(Bus(name='Source', Vnom=20))
    target = grid.add_bus(Bus(name='Target', Vnom=10))
    trafo = Transformer2W(bus_from=source, bus_to=target,
        HV=22 if nonunit_virtual else 20, LV=9.5 if nonunit_virtual else 10,
        r=.00244, x=.0305, g=conductance, b=susceptance, tap_module=tap)
    grid.add_transformer2w(trafo)
    before = (trafo.R, trafo.X, trafo.G, trafo.B, trafo.tap_module,
              trafo.HV, trafo.LV, source.Vnom, target.Vnom)
    model = get_transformer_pi_model(grid, trafo)
    vf, vt = 1.02+.05j, .96-.08j
    virtual_f, virtual_t = trafo.get_virtual_taps()
    static = compute_admittances(R=np.array([trafo.R]), X=np.array([trafo.X]),
        G=np.array([conductance]), B=np.array([susceptance]),
        tap_module=np.array([tap]), vtap_f=np.array([virtual_f]), vtap_t=np.array([virtual_t]),
        tap_angle=np.zeros(1), Cf=csc_matrix([[1., 0.]]), Ct=csc_matrix([[0., 1.]]),
        Yshunt_bus=np.zeros(2, dtype=complex), conn=np.zeros(1, dtype=int), seq=1)
    expected_f = (static.Yf @ np.array([vf, vt]))[0]
    expected_t = (static.Yt @ np.array([vf, vt]))[0]
    phase = np.exp(1j*np.array([0., -2*math.pi/3, 2*math.pi/3]))
    voltages = np.concatenate([vf*phase, vt*phase])
    expected = np.concatenate([expected_f*phase, expected_t*phase])
    omega = 2*math.pi*frequency
    response = frequency_response(model, voltages, omega)
    actual = np.array([response[v.uid] for v in model.out_vars])
    np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=1e-11)
    for offset, voltage, current in ((0, vf, expected_f), (3, vt, expected_t)):
        power = np.sum(voltages[offset:offset+3]*actual[offset:offset+3].conj())/3
        np.testing.assert_allclose(power, voltage*current.conjugate(), rtol=1e-10, atol=1e-11)

    for angle in (0., .37, 1.14, 2.4):
        rotation = np.exp(1j*angle)
        bindings = {uid: float(math.sqrt(2)*np.imag(value*rotation)) for uid, value in response.items()}
        bindings.update({v.uid: float(math.sqrt(2)*np.imag(value*rotation))
                         for v, value in zip(model.in_vars, voltages)})
        for var, expression in model.init_eqs.items():
            np.testing.assert_allclose(expression.eval_uid(bindings), bindings[var.uid], rtol=1e-10, atol=1e-10)
        for var, expression in zip(model.state_vars, model.state_eqs):
            expected_derivative = math.sqrt(2)*np.real(response[var.uid]*rotation)*omega
            np.testing.assert_allclose(expression.eval_uid(bindings), expected_derivative, rtol=1e-10, atol=1e-9)
        np.testing.assert_allclose([eq.eval_uid(bindings) for eq in model.algebraic_eqs], 0., atol=1e-10)
    assert before == (trafo.R, trafo.X, trafo.G, trafo.B, trafo.tap_module,
                      trafo.HV, trafo.LV, source.Vnom, target.Vnom)


def test_unsupported_phase_displacement_is_not_silently_ignored():
    grid = MultiCircuit()
    source = grid.add_bus(Bus(Vnom=20))
    target = grid.add_bus(Bus(Vnom=10))
    trafo = Transformer2W(bus_from=source, bus_to=target, HV=20, LV=10,
                         r=.01, x=.1, tap_phase=.2)
    with pytest.raises(ValueError, match='phase displacement'):
        get_transformer_pi_model(grid, trafo)
