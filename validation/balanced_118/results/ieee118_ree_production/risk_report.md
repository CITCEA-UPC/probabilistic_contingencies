# Contingency risk assessment

**Network** · IEEE118\_REE

| Catalogue cases | Resolved cases | Components |
| ---: | ---: | ---: |
| 28,680 | 23,860 | 239 |

## Assessment overview

**N−1** covers outages of one component. **N−2** covers outages of two
components in the same post-outage configuration.
**Coverage** is the share of cases with a resolved diagnosis. It includes
classifications assigned by screening and excludes unresolved cases from the
numerator.

| Level | Cases | Direct failures | Screened failures | Stable | Unresolved | Missing | Coverage |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N−1 | 239 | 11 | 0 | 207 | 21 | 0 | 91.2% |
| N−2 | 28,441 | 2,698 | 0 | 20,944 | 4,799 | 0 | 83.1% |

## Recorded reasons

For a screened failure, the reason describes the N−1 result that triggered
screening. The N−2 column counts the pairs assigned that reason by the
policy.

| Classification | Reason | N−1 | N−2 |
| :--- | :--- | ---: | ---: |
| Direct failure | Islanding | 9 | 2,180 |
| Direct failure | Voltage limits exceeded | 1 | 265 |
| Direct failure | Power flow nonconvergence | 1 | 252 |
| Direct failure | Growing Floquet mode | 0 | 1 |
| Unresolved | Not periodic | 20 | 4,571 |
| Unresolved | Reference without generator | 1 | 228 |

The report covers the catalogue in IEEE118\_REE.db. It counts each simultaneous N−2 pair once.
Missing combinations and inconclusive diagnoses remain unresolved.

## Component vulnerability

The index is the fraction of cases involving a component outage that are
classified as failures. The lower bound counts classified failures. The
upper bound also counts unresolved cases.

**Overall** pools all N−1 and N−2 cases involving the component and counts
each case equally. The **N−1** and **N−2** columns give the index within each
outage level. Component **coverage** is the share of its combined cases
with a resolved diagnosis.

### Highest overall index values

| Component | Overall | N−1 | N−2 | Coverage |
| :--- | ---: | ---: | ---: | ---: |
| 9\_10\_1 (Line 12) | 100.0% | 100.0% | 100.0% | 100.0% |
| 12\_117\_1 (Line 17) | 100.0% | 100.0% | 100.0% | 100.0% |
| 71\_73\_1 (Line 113) | 100.0% | 100.0% | 100.0% | 100.0% |
| 85\_86\_1 (Line 134) | 100.0% | 100.0% | 100.0% | 100.0% |
| 86\_87\_1 (Line 137) | 100.0% | 100.0% | 100.0% | 100.0% |
| 110\_111\_1 (Line 172) | 100.0% | 100.0% | 100.0% | 100.0% |
| 110\_112\_1 (Line 173) | 100.0% | 100.0% | 100.0% | 100.0% |
| 8\_9\_1 (Trafo 9) | 100.0% | 100.0% | 100.0% | 100.0% |
| 68\_116\_1 (Trafo 10) | 100.0% | 100.0% | 100.0% | 100.0% |
| 10\_1 (Gen 3) | 99.6%–100.0% | 100.0% | 99.6%–100.0% | 99.6% |

Showing 10 of 239 components. 9 components share the highest overall interval.

### Components with the most unresolved cases

| Component | N−1 | N−2 | Total | Coverage |
| :--- | ---: | ---: | ---: | ---: |
| 54\_1 (Gen 20) | 1 | 228 | 229 | 4.2% |
| 65\_1 (Gen 26) | 1 | 228 | 229 | 4.2% |
| 59\_1 (Gen 23) | 1 | 227 | 228 | 4.6% |
| 77\_1 (Gen 33) | 1 | 227 | 228 | 4.6% |
| 80\_1 (Gen 34) | 1 | 227 | 228 | 4.6% |

## Reading the results

The index describes the supplied operating point and the assessment policy.
Estimating outage probabilities and comparing event severity require
additional inputs.

- [IEEE118\_REE\_risk\_index.csv](IEEE118_REE_risk_index.csv) lists every component and its bounds.
- [IEEE118\_REE\_scenarios.csv](IEEE118_REE_scenarios.csv) traces each catalogue diagnosis to its source cases.
- [IEEE118\_REE\_summary.json](IEEE118_REE_summary.json) contains the outcome counts and reason codes.
- [Component vulnerability plots](risk_group.svg) show the contributions
  from N−1, N−2 and unresolved cases.
