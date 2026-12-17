"""Check whether each machine's steady-state field voltage fits under the exciter ceiling.

The complete EMT generator's exciter (generator_emt_type_template.get_exciter_emt)
has a field-voltage ceiling ``hard_sat(VfeMaxPu - Kd * |i_f|, -5.1, 5)`` with
VfeMaxPu = 5 and Kd = 0.1. At a true equilibrium the regulator output y4 equals
the field feedback Ke*Vf + saturation, so the equilibrium exists only if
Vf + S(Vf) <= 5 - 0.1*Vf, i.e. Vf below about 4.5 pu. If the power flow asks a
machine for more excitation than that, initialization sets the states anyway
and Vf drifts: the orbit cannot close.

The steady-state field voltage of the Sauer-Pai machine (Kfd = 1, IRPu = Vf) is
computed here from the solved power flow with the classical phasor relations,
on the system base used by the EMT template, for each machine-data option.
"""

from __future__ import annotations

import argparse
from typing import Dict, List, Tuple

import numpy as np

from case_builder import CASE_NAMES, build_pf_options, load_case
import VeraGridEngine.api as vge
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults

STAMP_RS: float = 0.0025
STAMP_XD: float = 1.8
STAMP_XQ: float = 1.7
TEMPLATE_XQ: float = 1.7
VFE_MAX: float = 5.0
KD: float = 0.1
AEX: float = 0.02
BEX: float = 0.01


def field_voltage(v: complex, s_pu: complex, ra: float, xd: float, xq: float) -> float:
    """Steady-state field voltage (E_fd = E_q' + (xd - xd') i_d reduces to E_q + (xd - xq) i_d).

    :param v: Terminal voltage phasor (pu).
    :param s_pu: Injected complex power on the system base (pu).
    :param ra: Armature resistance (system-base pu).
    :param xd: d-axis synchronous reactance (system-base pu).
    :param xq: q-axis synchronous reactance (system-base pu).
    :return: Field voltage in pu.
    """
    current: complex = np.conj(s_pu / v)
    eq_phasor: complex = v + complex(ra, xq) * current
    delta: float = float(np.angle(eq_phasor))
    i_d: float = float(np.real(current * np.exp(-1j * (delta - np.pi / 2.0))))
    return float(abs(eq_phasor) + (xd - xq) * i_d)


def ceiling_margin(vf: float) -> float:
    """Distance between the exciter ceiling and the feedback needed to hold ``vf``.

    :param vf: Field voltage (pu).
    :return: Ceiling minus required regulator output; negative means no equilibrium.
    """
    saturation: float = AEX * vf * (np.exp(BEX * (vf - 1.0)) - 1.0) if vf > 1.0 else 0.0
    ceiling: float = min(max(VFE_MAX - KD * abs(vf), -5.1), 5.0)
    return ceiling - (vf + saturation)


def diagnose(case_name: str, q_limits: bool) -> None:
    """Print the machines whose equilibrium field voltage violates the ceiling.

    :param case_name: Study case.
    :param q_limits: Enforce Q limits in the power flow.
    :return: None.
    """
    grid: MultiCircuit = load_case(case_name)
    results: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=q_limits))
    bus_index: Dict[object, int] = {bus: i for i, bus in enumerate(grid.buses)}
    sbase: float = float(grid.Sbase)
    for option in ("system", "mbase"):
        rows: List[Tuple[str, float, float, float, float, float]] = list()
        for index, generator in enumerate(grid.generators):
            v: complex = complex(results.voltage[bus_index[generator.bus]])
            s_pu: complex = complex(results.gen_p[index], results.gen_q[index]) / sbase
            if option == "system":
                ra, xd, xq = 1.0e-20, 1.0e-20, TEMPLATE_XQ
            else:
                ratio: float = sbase / float(generator.Snom)
                ra, xd, xq = STAMP_RS * ratio, STAMP_XD * ratio, STAMP_XQ * ratio
            vf: float = field_voltage(v, s_pu, ra, xd, xq)
            rows.append((generator.name, float(results.gen_p[index]), float(results.gen_q[index]),
                         float(generator.Qmax), vf, ceiling_margin(vf)))
        bad = [row for row in rows if row[5] < 0.0 or row[4] < 0.0]
        vfs = np.array([row[4] for row in rows])
        print(f"[{case_name} | Q limits {'on' if q_limits else 'off'} | {option}] "
              f"Vf range [{vfs.min():.2f}, {vfs.max():.2f}] pu, {len(bad)} machines without an exciter equilibrium")
        for name, p, q, qmax, vf, margin in sorted(bad, key=lambda r: r[5])[:12]:
            print(f"    {name:8s} P={p:7.1f} MW  Q={q:7.1f} MVAr (Qmax {qmax:6.1f})  Vf={vf:6.2f}  margin={margin:6.2f}")


def main() -> None:
    """Run the diagnosis.

    :return: None.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", default="nrel_ree_dispatch", choices=CASE_NAMES)
    args = parser.parse_args()
    for q_limits in (False, True):
        diagnose(args.case, q_limits)


if __name__ == "__main__":
    main()
