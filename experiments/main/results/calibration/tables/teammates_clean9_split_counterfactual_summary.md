# TEAMMATES clean9 Split-Learned Counterfactual Summary

This table evaluates proof sensitivity on held-out TEAMMATES clean9 test splits
using only the rule libraries learned from the corresponding train split.  Only
the six cases that exported an accepted run-local rule library are included.

| Target | Complexity | Queries | Initially supported | Critical fact rate | Alternative fact rate | All-selected alternative rate | Mean sec/query |
|---|---|---:|---:|---:|---:|---:|---:|
| canCallClass | mid | 40 | 40 | 0.317 | 0.683 | 0.500 | 0.034 |
| canCallClass | xlarge | 40 | 40 | 0.317 | 0.683 | 0.500 | 0.034 |
| isAllowedToUse | small | 1 | 1 | 1.000 | 0.000 | 0.000 | 0.002 |
| isAllowedToUse | mid | 1 | 1 | 1.000 | 0.000 | 0.000 | 0.002 |
| isAllowedToUse | xlarge | 1 | 1 | 1.000 | 0.000 | 0.000 | 0.002 |
| overridesMethod | xlarge | 40 | 40 | 1.000 | 0.000 | 0.000 | 0.059 |

Interpretation:

- `canCallClass` has redundant call evidence: removing one proof fact often
  leaves another evidence path.
- `isAllowedToUse` has only one held-out positive query per split, so its
  counterfactual result is illustrative rather than statistically strong.
- `overridesMethod` is proof-sensitive: sampled proofs rely on critical
  membership/inheritance/signature facts.

Result directory:

- `results/learn_then_reason_teammates_clean9/counterfactual/`

