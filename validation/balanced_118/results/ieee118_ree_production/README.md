# IEEE 118 REE production results

These files contain the final direct contingency assessment for the
[balanced IEEE 118 REE case](../../cases/IEEE118busNREL_balanced_REE.raw).
The catalogue covers 239 single outages and 28,441 unique double outages.
The SQLite database and report are from the one-node run. The final comparator
verified the same diagnoses across the independent 1, 2, 4, 8 and 16 node runs
and agreement of the resolved spectra within 1e-6 s⁻¹.

The production run used VeraGrid engine revision 11ce9bd95, the supplied
50 Hz model, and dense Floquet analysis with StructuralCompiled and 600
trapezoidal steps per period. The growth threshold was 1e-6 s⁻¹. One pair
crossed below that threshold at finer time steps in a separate StructuralAD
sensitivity check. The database preserves the 600-step production labels.

- [SQLite database](IEEE118_REE.db) with the full catalogue and component metadata
- [Risk report](risk_report.md) with counts, diagnostic coverage and the ranking
- [Component index](IEEE118_REE_risk_index.csv) and [scenario table](IEEE118_REE_scenarios.csv)
- [Machine-readable outcome summary](IEEE118_REE_summary.json)
- [Overall](risk_group.svg), [line](risk_lines.svg), [generator](risk_generators.svg)
  and [transformer](risk_transformers.svg) rankings
- [Five-series comparison](timings.json). Timing fields include recovery and
  overlapping jobs and do not provide a controlled strong-scaling speedup.

The source campaign is the MareNostrum GPFS Projects run
**validation/balanced118_lt96PqYP/full_ovDQGpJt/**. Checkpoints and logs are
retained with that run.
