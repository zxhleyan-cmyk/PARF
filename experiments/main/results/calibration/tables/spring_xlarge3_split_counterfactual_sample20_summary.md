# Spring xlarge3 Split-Learned Counterfactual Sample-20 Summary

This table evaluates counterfactual proof sensitivity on the held-out test split
using only the rule libraries learned from the corresponding seed-0 train split.
No historical full-task rule library is used.

| Target | Test queries | Initially supported | Initial support rate | Critical fact rate | Alternative fact rate | All-selected alternative rate | Mean sec/query |
|---|---:|---:|---:|---:|---:|---:|---:|
| canCallClass | 20 | 20 | 1.000 | 0.667 | 0.333 | 0.200 | 3.234 |
| isAllowedToUse | 20 | 16 | 0.800 | 0.167 | 0.833 | 0.625 | 3.229 |
| overridesMethod | 20 | 20 | 1.000 | 1.000 | 0.000 | 0.000 | 3.258 |

Interpretation:

- `canCallClass` has both critical and redundant evidence: removing one proof
  fact often breaks a specific proof, but alternative method-call paths can
  still support the relation.
- `isAllowedToUse` is conservative: four of the first twenty positive test
  queries are initially INCONCLUSIVE under the train-split learned rule.  Among
  supported queries, most individual facts have alternative package-dependency
  evidence.
- `overridesMethod` is proof-sensitive: membership, inheritance, and signature
  facts are critical in the sampled proofs.

Result files:

- `results/learn_then_reason_spring/counterfactual/spring_canCallClass_seed0_test_counterfactual_sample20.json`
- `results/learn_then_reason_spring/counterfactual/spring_isAllowedToUse_seed0_test_counterfactual_sample20.json`
- `results/learn_then_reason_spring/counterfactual/spring_overridesMethod_seed0_test_counterfactual_sample20.json`

