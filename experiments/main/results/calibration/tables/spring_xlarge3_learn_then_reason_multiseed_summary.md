# Spring xlarge3 Learn-Then-Reason Multi-Seed Summary

Protocol: seeded stratified split, train 50 positive / 100 negative examples,
test 150 positive / 300 negative examples.  For each seed, PARF learns on the
train split, exports only the accepted rules from that run, and reasons over the
held-out test split.  No historical full-task rule library is used.

## Per-Seed Results

| Target | Seed | Learn F1 | Rules | Test accuracy | Supported precision | Supported recall | Unsupported recall | Inconclusive rate | Supported negatives | No-rule accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| canCallClass | 0 | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0 | 0.667 |
| canCallClass | 1 | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0 | 0.667 |
| canCallClass | 2 | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0 | 0.667 |
| isAllowedToUse | 0 | 0.936 | 1 | 0.940 | 1.000 | 0.820 | 1.000 | 0.060 | 0 | 0.667 |
| isAllowedToUse | 1 | 0.925 | 1 | 0.942 | 1.000 | 0.827 | 1.000 | 0.058 | 0 | 0.667 |
| isAllowedToUse | 2 | 0.925 | 1 | 0.942 | 1.000 | 0.827 | 1.000 | 0.058 | 0 | 0.667 |
| overridesMethod | 0 | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0 | 0.667 |
| overridesMethod | 1 | 1.000 | 1 | 0.998 | 0.993 | 1.000 | 0.997 | 0.000 | 1 | 0.667 |
| overridesMethod | 2 | 1.000 | 1 | 0.998 | 0.993 | 1.000 | 0.997 | 0.000 | 1 | 0.667 |

## Mean and Standard Deviation Across Seeds

| Target | Test accuracy | Supported precision | Supported recall | Unsupported recall | Inconclusive rate |
|---|---:|---:|---:|---:|---:|
| canCallClass | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 |
| isAllowedToUse | 0.941 ± 0.001 | 1.000 ± 0.000 | 0.824 ± 0.004 | 1.000 ± 0.000 | 0.059 ± 0.001 |
| overridesMethod | 0.999 ± 0.001 | 0.996 ± 0.004 | 1.000 ± 0.000 | 0.998 ± 0.002 | 0.000 ± 0.000 |

Notes:

- `canCallClass` is perfectly stable across all three splits.
- `isAllowedToUse` is stable but conservative: all errors are positive examples
  left INCONCLUSIVE.
- `overridesMethod` has one false SUPPORTED negative in seed 1 and one in seed 2.
- The no-rule baseline is 0.667 for every split because the held-out test set
  contains 150 positives and 300 negatives; without learned rules, positives
  remain INCONCLUSIVE while explicit negatives are UNSUPPORTED.
