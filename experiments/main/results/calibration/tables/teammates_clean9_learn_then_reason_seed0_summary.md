# TEAMMATES clean9 Learn-Then-Reason Seed-0 Summary

Protocol: seeded stratified split.  For `isAllowedToUse`, each task has only
2 positive and 4 negative examples, so the split uses 1 positive and 2 negative
training examples.  For `canCallClass` and `overridesMethod`, the split uses
40 positive and 80 negative training examples, with the remaining examples held
out for reasoning.  Rules are exported only from the current train-split run.

| Target | Complexity | Train pos/neg | Test examples | Learn status | Learn F1 | Learned rules | Test accuracy | Supported precision | Supported recall | Inconclusive rate | No-rule accuracy |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| isAllowedToUse | small | 1 / 2 | 3 | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| isAllowedToUse | mid | 1 / 2 | 3 | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| isAllowedToUse | xlarge | 1 / 2 | 3 | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| canCallClass | small | 40 / 80 | 120 | candidate_rejected | 0.636 | 0 | 0.667 | 0.000 | 0.000 | 0.333 | 0.667 |
| canCallClass | mid | 40 / 80 | 120 | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| canCallClass | xlarge | 40 / 80 | 120 | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |
| overridesMethod | small | 40 / 80 | 120 | candidate_rejected | n/a | 0 | 0.667 | 0.000 | 0.000 | 0.333 | 0.667 |
| overridesMethod | mid | 40 / 80 | 120 | candidate_rejected | 0.738 | 0 | 0.667 | 0.000 | 0.000 | 0.333 | 0.667 |
| overridesMethod | xlarge | 40 / 80 | 120 | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.667 |

Aggregate:

- 6/9 cases export an accepted run-local rule library.
- Mean test accuracy across all nine cases is 0.889.
- Failed learning cases do not produce false supports; they behave like the
  no-rule baseline and leave positives INCONCLUSIVE.

Result directory:

- `results/learn_then_reason_teammates_clean9/`

