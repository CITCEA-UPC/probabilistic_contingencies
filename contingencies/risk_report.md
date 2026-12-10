# Contingency risk assessment

**Network** · $network

| Catalogue cases | Resolved cases | Components |
| ---: | ---: | ---: |
| $total | $resolved | $components |

## Assessment overview

**N−1** covers outages of one component. **N−2** covers outages of two
components in the same post-outage configuration.
**Coverage** is the share of cases with a resolved diagnosis. It includes
classifications assigned by screening and excludes unresolved cases from the
numerator.

$outcomes
$screening_note
## Recorded reasons

For a screened failure, the reason describes the N−1 result that triggered
screening. The N−2 column counts the pairs assigned that reason by the
policy.

$reasons

The report covers the catalogue in $database. It counts $counting.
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

$ranking

$ranking_note

### Components with the most unresolved cases

$unresolved_components

## Reading the results

The index describes the supplied operating point and the assessment policy.
Estimating outage probabilities and comparing event severity require
additional inputs.
$weighting
- $index_csv lists every component and its bounds.
- $scenarios_csv traces each catalogue diagnosis to its source cases.
- $summary_json contains the outcome counts and reason codes.
- [Component vulnerability plots](risk_group.svg) show the contributions
  from N−1, N−2 and unresolved cases.
