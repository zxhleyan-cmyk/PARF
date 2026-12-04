# Typed Symbolic Baseline Summary

Compare deterministic typed-path guidance against existing agent ablation arms.

## Conclusion

- `supported`: Typed heuristic accepted rules on 2/3 targets under the same split-based learn-then-reason protocol.
- `boundary`: 1/3 typed heuristic targets did not meet the strict F1 threshold, showing that deterministic typed paths are a strong but incomplete baseline.

## Rows

| method | target | learn_status | train_f1 | train_precision | train_recall | candidate_count | heldout_accuracy | heldout_precision | heldout_recall | inconclusive_rate | false_supported_negatives | learn_elapsed_seconds | reason_elapsed_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| typed_heuristic | canCallClass | ok | 1.0000 | 1.0000 | 1.0000 | 40 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 73.8151 | 59.3509 |
| typed_heuristic | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 40 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 113.6225 | 59.5981 |
| typed_heuristic | overridesMethod | candidate_rejected | 0.7952 | 1.0000 | 0.6600 | 40 | 0.6667 | 0.0000 | 0.0000 | 1.0000 | 0 | 60.0795 | 58.1898 |
| full_para | canCallClass | ok | 1.0000 | 1.0000 | 1.0000 | 3 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 83.8459 | 63.4091 |
| full_para | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 4 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 112.9173 | 64.3089 |
| full_para | overridesMethod | ok | 1.0000 | 1.0000 | 1.0000 | 20 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 88.4241 | 65.0591 |
| schema_only | canCallClass | ok | 0.8095 | 1.0000 | 0.6800 | 1 | 0.8956 | 1.0000 | 0.6867 | 0.7711 | 0 | 98.8679 | 61.1907 |
| schema_only | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 3 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 103.5881 | 63.8731 |
| schema_only | overridesMethod | candidate_rejected | 0.7952 | 1.0000 | 0.6600 | 44 | 0.6667 | 0.0000 | 0.0000 | 1.0000 | 0 | 102.8975 | 67.5336 |
| witness_only | canCallClass | ok | 0.8095 | 1.0000 | 0.6800 | 1 | 0.8956 | 1.0000 | 0.6867 | 0.7711 | 0 | 80.8191 | 64.0864 |
| witness_only | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 1 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 79.7843 | 62.4865 |
| witness_only | overridesMethod | ok | 1.0000 | 1.0000 | 1.0000 | 4 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 82.8490 | 61.9915 |

## By Target

### canCallClass

| method | target | learn_status | train_f1 | train_precision | train_recall | candidate_count | heldout_accuracy | heldout_precision | heldout_recall | inconclusive_rate | false_supported_negatives | learn_elapsed_seconds | reason_elapsed_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| full_para | canCallClass | ok | 1.0000 | 1.0000 | 1.0000 | 3 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 83.8459 | 63.4091 |
| schema_only | canCallClass | ok | 0.8095 | 1.0000 | 0.6800 | 1 | 0.8956 | 1.0000 | 0.6867 | 0.7711 | 0 | 98.8679 | 61.1907 |
| typed_heuristic | canCallClass | ok | 1.0000 | 1.0000 | 1.0000 | 40 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 73.8151 | 59.3509 |
| witness_only | canCallClass | ok | 0.8095 | 1.0000 | 0.6800 | 1 | 0.8956 | 1.0000 | 0.6867 | 0.7711 | 0 | 80.8191 | 64.0864 |

### isAllowedToUse

| method | target | learn_status | train_f1 | train_precision | train_recall | candidate_count | heldout_accuracy | heldout_precision | heldout_recall | inconclusive_rate | false_supported_negatives | learn_elapsed_seconds | reason_elapsed_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| full_para | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 4 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 112.9173 | 64.3089 |
| schema_only | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 3 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 103.5881 | 63.8731 |
| typed_heuristic | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 40 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 113.6225 | 59.5981 |
| witness_only | isAllowedToUse | ok | 0.9362 | 1.0000 | 0.8800 | 1 | 0.9400 | 1.0000 | 0.8200 | 0.7267 | 0 | 79.7843 | 62.4865 |

### overridesMethod

| method | target | learn_status | train_f1 | train_precision | train_recall | candidate_count | heldout_accuracy | heldout_precision | heldout_recall | inconclusive_rate | false_supported_negatives | learn_elapsed_seconds | reason_elapsed_seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| full_para | overridesMethod | ok | 1.0000 | 1.0000 | 1.0000 | 20 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 88.4241 | 65.0591 |
| schema_only | overridesMethod | candidate_rejected | 0.7952 | 1.0000 | 0.6600 | 44 | 0.6667 | 0.0000 | 0.0000 | 1.0000 | 0 | 102.8975 | 67.5336 |
| typed_heuristic | overridesMethod | candidate_rejected | 0.7952 | 1.0000 | 0.6600 | 40 | 0.6667 | 0.0000 | 0.0000 | 1.0000 | 0 | 60.0795 | 58.1898 |
| witness_only | overridesMethod | ok | 1.0000 | 1.0000 | 1.0000 | 4 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0 | 82.8490 | 61.9915 |
