"""Balanced three-wire EMT equivalent of a fixed transformer two-port.

Preserves the static R/X, G/B half-shunts, magnitude tap and virtual taps.
No devices are added to the grid. Initial expressions assume positive-sequence
fundamental waveforms; this is not an unbalanced transformer winding model.
"""
import math

from VeraGridEngine.Templates.Emt.transformer_emt_template import get_series_transformer_emt_template


def get_transformer_pi_model(grid, transformer):
    """Return a fixed-parameter EMT block matching the static pi admittance.

    Internal voltages are Vf/a and Vt/b, with a=tap*vtap_f and b=vtap_t.
    The series current J obeys L*dJ/dt=Vf/a-Vt/b-R*J. Terminal currents
    are J/a+Ysh*Vf/(2*a²) and -J/b+Ysh*Vt/(2*b²), respectively.
    """
    r, x, g, susceptance = map(float, (transformer.R, transformer.X,
                                      transformer.G, transformer.B))
    tap = float(transformer.tap_module)
    virtual_from, virtual_to = map(float, transformer.get_virtual_taps())
    frequency = float(grid.fBase)
    if not all(math.isfinite(v) for v in (r, x, g, susceptance, tap,
                                         virtual_from, virtual_to, frequency)):
        raise ValueError(f"Non-finite transformer data: {transformer.name}")
    if x <= 0 or frequency <= 0 or min(tap, virtual_from, virtual_to) <= 0:
        raise ValueError(f"Transformer pi model needs X, frequency and taps > 0: {transformer.name}")
    if abs(float(transformer.tap_phase)) > 1e-12 or int(transformer.vector_group_number) != 0:
        raise ValueError(f"Transformer pi model does not support phase displacement: {transformer.name}")

    vf = grid.var_factory
    # Reuse the native port contract and editor projection. Replace its fixed
    # series-only equations before attaching the model to the device.
    model = get_series_transformer_emt_template(
        vf=vf, name=f"{transformer.name}_pi", r=r, x=x, tap_module=tap,
    ).block
    voltage_from, voltage_to = model.in_vars[:3], model.in_vars[3:]
    current_from, current_to = model.out_vars[:3], model.out_vars[3:]
    series = list(model.state_vars)
    model.api_obj_mapping.clear()
    model.parameters.clear()
    model.init_eqs.clear()
    model.diff_init_eqs.clear()

    a, b = tap * virtual_from, virtual_to
    omega = 2 * math.pi * frequency
    inductance = x / omega
    model.state_eqs = [(voltage_from[k] / a - voltage_to[k] / b - r * series[k]) / inductance
                       for k in range(3)]
    shunt_from = [g / (2*a*a) * v for v in voltage_from]
    shunt_to = [g / (2*b*b) * v for v in voltage_to]

    for voltages, shunts, ratio, side in (
            (voltage_from, shunt_from, a, "f"), (voltage_to, shunt_to, b, "t")):
        if susceptance == 0:
            continue
        reactive = [vf.add_var(f"i_sh_{side}_{phase}") for phase in "ABC"]
        if susceptance > 0:
            capacitance = susceptance / (2 * omega * ratio * ratio)
            charge = [vf.add_var(f"q_sh_{side}_{phase}") for phase in "ABC"]
            for k, phase in enumerate("ABC"):
                model.state_vars.append(charge[k])
                model.diff_vars.append(vf.add_diff_var(f"dq_sh_{side}_{phase}", base_var=charge[k]))
                model.state_eqs.append(reactive[k])
                model.algebraic_vars.append(reactive[k])
                model.init_eqs[charge[k]] = capacitance * voltages[k]
            # Capacitive constraints are collected after the native terminal
            # equations below. They determine actual voltage derivatives.
        else:
            shunt_inductance = -2 * ratio * ratio / (omega * susceptance)
            for k, phase in enumerate("ABC"):
                model.state_vars.append(reactive[k])
                model.diff_vars.append(vf.add_diff_var(f"di_sh_{side}_{phase}", base_var=reactive[k]))
                model.state_eqs.append(voltages[k] / shunt_inductance)
        for k in range(3):
            # Positive-sequence derivative at the initial operating point.
            derivative = omega / math.sqrt(3) * (voltages[(k+2) % 3] - voltages[(k+1) % 3])
            model.init_eqs[reactive[k]] = susceptance / (2 * omega * ratio * ratio) * derivative
            shunts[k] = shunts[k] + reactive[k]

    model.algebraic_eqs = (
        [current_from[k] - series[k] / a - shunt_from[k] for k in range(3)]
        + [current_to[k] + series[k] / b - shunt_to[k] for k in range(3)]
    )
    if susceptance > 0:
        # State order: J_ABC, q_from_ABC, q_to_ABC.
        for offset, voltages, ratio in ((3, voltage_from, a), (6, voltage_to, b)):
            capacitance = susceptance / (2 * omega * ratio * ratio)
            model.algebraic_eqs.extend(model.state_vars[offset+k] - capacitance * voltages[k]
                                       for k in range(3))
    for k in range(3):
        model.init_eqs[series[k]] = .5 * (
            a * (current_from[k] - shunt_from[k])
            - b * (current_to[k] - shunt_to[k]))
    model.diff_init_eqs = dict(zip(model.diff_vars, model.state_eqs))
    return model
