# Balanced IEEE 118 base case and EMT/Floquet stability

This folder rebuilds the 118-bus base case used in the manuscript and checks it with
the same EMT models (`get_complete_generator_template_emt`, π lines, fixed π
transformers from `contingencies/transformer_model.py`, floating-star RL loads,
constant-reactance shunts). Two problems of `IEEE118busNREL.raw` are addressed.

1. **Dispatch gap.** The RAW has 3727 MW of load but 9687 MW of scheduled PG. The slack
   at bus 65 absorbs 4533 MW and supplies 1682 MVAr against a 366 MVAr limit. The file is
   `IEEE118busREE_Winter_Solved_mod_PQ_91Loads.raw` (28 units, 3793 MW) with 26 units
   added without redispatch.
2. **Machine data.** The RAW import leaves the generator R1/X1/X0 at 1e-20, and the
   EMT generator template reads `x_d` from X1. Every other machine parameter is a
   template default (H = 5 s, x'_d = 0.3, ...), interpreted as per unit on the 100 MVA
   system base for every unit. The EMT generator template has no machine-base
   (Snom) conversion of its own: the device mapping passes R1/X1/X0 through unchanged.

## Cases (`case_builder.py`)

| Case | What it is |
|---|---|
| `nrel_raw` | `IEEE118busNREL.raw` as is (the manuscript's case). |
| `nrel_ree_dispatch` | NREL network, generator PG from the REE parent RAW matched by name, the 26 added units at 0 MW, slack at bus 65. Exported as `cases/IEEE118busNREL_balanced_REE.raw`. |
| `nrel_rebalanced` | NREL network, PG scaled pro rata to MBASE, slack at bus 69. Exported as `cases/IEEE118busNREL_balanced_prorata.raw`. |
| `ieee118_v2` | Standard `IEEE 118 Bus v2.raw` (60 Hz, slack 69), with machine ratings inferred for the machine-base option. |

The exported RAW files were reloaded and re-solved. They reproduce the in-memory power
flows (50 Hz, `export_balanced_cases.py`).

## Machine-data options (`emt_floquet_study.py --machine-base`)

* `system`: the manuscript's setup (template defaults on 100 MVA, x_d = 1e-20).
* `mbase`: STAMP synchronous-machine data (`IEEE_118_FULL_data_sg_original.xlsx`:
  Xd 1.8, Xd' 0.3, Xd'' 0.25, Xq 1.7, Xq' 0.55, Xq'' 0.25, Xl 0.2, Rs 0.0025, Td0' 8,
  Td0'' 0.03, Tq0' 0.4, Tq0'' 0.05, H 6.5 s, 5 % droop) on each unit's MBASE, converted
  once to the system base before the template reads it.
* `system_xd`: the manuscript's template with only R1/X1/X0 set to 0.0025/1.8/0.15
  on the system base.

`--q-limits` respects generator reactive limits in the power flow that initializes the
EMT model. It solves with Q limits, then holds every unit that is at a limit, or off its
voltage set point, at that Q (PQ), so that a plain power flow reproduces the limited
solution. Without it, unit 19_1 (40 MVA) absorbs −114 MVAr in the REE dispatch. Its
exciter then cannot reach the required field voltage (ceiling ≈ 4.5 pu), and the
"initial" state drifts by about 1 % of Vf per cycle.

## Floquet method

One period is captured with the trapezoidal DAE solver, and its closure is checked
(≤ 1e-4, angles wrapped). The consistent tangent is projected as in the manuscript's
workflow. `--eig-method dense` (the default) then builds the whole projected period map
by pushing 64 unit vectors through the cached LU factors at a time, and takes its full
spectrum. `--eig-method arpack` keeps the largest-magnitude Krylov solve. On IEEE 9 the
dense map is exact and about 100 times faster than ARPACK. ARPACK needs 20 to 100 times
the operator dimension in applications, because the leading multipliers cluster near 1.
Asking for one mode never converged, and tol 1e-4 returned wrong exponents. 300 steps
per period changes the leading exponent by about 5e-5 s⁻¹. 150 steps can move it past
the 1e-3 stability threshold.

## Results (`results/emt_floquet_summary.csv`)

| Case | Machine data | Q limits | Verdict | max Re (1/s) |
|---|---|---|---|---|
| `nrel_raw` (manuscript) | system | no | unstable | +32.08 (the manuscript's value) |
| `nrel_ree_dispatch` | system | no | unstable, 2 modes | +3.957, +0.967 (real) |
| `nrel_ree_dispatch` | mbase | yes | **stable** | 3e-12 (neutral modes only) |
| `nrel_ree_dispatch` | system_xd | yes / no | no steady state | 65_1, 80_1 and 100_1 saturate their exciters |
| `ieee118_v2` | system | no | **stable** | 1e-11 |
| `ieee118_v2` | mbase | yes | **stable** | 1e-11 |

All the stable and unstable verdicts above come from periodic orbits (closure ≤ 7e-5).
The growing modes of the manuscript's models are real and non-oscillating (0 Hz). The
+32 s⁻¹ mode comes from the dispatch gap, and x_d = 1e-20 still leaves +3.96 s⁻¹
with a balanced dispatch. With the same models, v2 is stable, so the instability
depends on the operating point. With machine data on each unit's rating and reactive
limits respected, the balanced REE case is stable.

`init_steady_state_check.py` simulates 10 undisturbed periods and reports, per state
group, the rate at t = 0 and the drift in the first and last period. When an
equilibrium exists, the initialization is a true steady state: machine and controller
rates are about 1e-14, and drifts are about 1e-6 per period. The network abc states
settle from about 3e-5 to 1e-6, which is the continuous-time initialization started
on the discrete trapezoidal map. When there is no equilibrium, the exciter rate at
t = 0 is O(1). `diagnose_exciter_init.py` computes the required field voltage of every
unit from the power-flow phasors and compares it with the exciter ceiling.

The static N-1 census of `nrel_raw` and `nrel_ree_dispatch` (239 outages each) is in
`results/n1_static_*.csv`.

## Running

From this folder, with the `VeraGrid_TenSyGrid` and `stability_analysis` submodules
checked out:

```bash
python static_study.py --n1 nrel_raw nrel_ree_dispatch
python export_balanced_cases.py
python emt_floquet_study.py --case nrel_ree_dispatch --machine-base mbase --q-limits --modes 6
python emt_floquet_study.py --case ieee118_v2 --machine-base system --modes 6
python init_steady_state_check.py --case nrel_ree_dispatch --machine-base mbase --q-limits
```

Each EMT/Floquet case took 5 to 7 minutes on one core, using a VeraGrid build whose EMT
consistent initialization evaluates the residual and the Jacobian without numba. With
numba, that compile alone can take close to an hour on the 118 grid.
