# Cross-Project Transfer Summary

## Overall

- Runs: 72
- Valid runs: 70
- Projects: 4
- Families: 3
- False-supported negatives: 0

## By Project and Method

| project | method | valid_runs | admission_rate | mean_heldout_precision | mean_heldout_recall | mean_negative_non_support | false_supported_negatives | mean_inconclusive_rate | mean_elapsed_seconds | fact_lines_max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| commons_lang | graphrag | 9 | 0.7778 | 0.7778 | 0.7278 | 1.0000 | 0 | 0.7574 | 11.6431 | 90563 |
| commons_lang | heuristic | 9 | 0.6667 | 0.6667 | 0.6667 | 1.0000 | 0 | 0.7778 | 5.1649 | 90563 |
| dubbo | graphrag | 9 | 0.6667 | 0.6667 | 0.6667 | 1.0000 | 0 | 0.7778 | 57.0929 | 587343 |
| dubbo | heuristic | 9 | 0.6667 | 0.6667 | 0.6667 | 1.0000 | 0 | 0.7778 | 32.7438 | 587343 |
| guava | graphrag | 7 | 1.0000 | 1.0000 | 0.9643 | 1.0000 | 0 | 0.6786 | 96.7715 | 964663 |
| guava | heuristic | 9 | 0.6667 | 0.6667 | 0.6667 | 1.0000 | 0 | 0.7778 | 46.7117 | 964663 |
| junit5 | graphrag | 9 | 0.6667 | 0.6667 | 0.6667 | 1.0000 | 0 | 0.7778 | 23.9571 | 152225 |
| junit5 | heuristic | 9 | 0.6667 | 0.6667 | 0.6667 | 1.0000 | 0 | 0.7778 | 8.7266 | 152225 |

## By Target Family and Method

| family | method | valid_runs | admission_rate | mean_heldout_precision | mean_heldout_recall | mean_negative_non_support | false_supported_negatives | mean_inconclusive_rate | mean_elapsed_seconds | fact_lines_max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| class_interaction | graphrag | 12 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 41.4693 | 964663 |
| class_interaction | heuristic | 12 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0 | 1.0000 | 21.5795 | 964663 |
| method_signature | graphrag | 12 | 0.3333 | 0.3333 | 0.2750 | 1.0000 | 0 | 0.9083 | 45.8996 | 964663 |
| method_signature | heuristic | 12 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 22.8296 | 964663 |
| package_dependency | graphrag | 10 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 46.3212 | 964663 |
| package_dependency | heuristic | 12 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 25.6011 | 964663 |

## Project x Family x Method

| project | family | method | valid_runs | admission_rate | mean_heldout_precision | mean_heldout_recall | mean_negative_non_support | false_supported_negatives | mean_inconclusive_rate | mean_elapsed_seconds | fact_lines_max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| commons_lang | class_interaction | graphrag | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 12.2680 | 90563 |
| commons_lang | class_interaction | heuristic | 3 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0 | 1.0000 | 4.8766 | 90563 |
| commons_lang | method_signature | graphrag | 3 | 0.3333 | 0.3333 | 0.1833 | 1.0000 | 0 | 0.9389 | 6.7637 | 90563 |
| commons_lang | method_signature | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 4.8384 | 90563 |
| commons_lang | package_dependency | graphrag | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 15.8977 | 90563 |
| commons_lang | package_dependency | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 5.7796 | 90563 |
| dubbo | class_interaction | graphrag | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 62.7676 | 587343 |
| dubbo | class_interaction | heuristic | 3 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0 | 1.0000 | 31.2284 | 587343 |
| dubbo | method_signature | graphrag | 3 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0 | 1.0000 | 50.0579 | 587343 |
| dubbo | method_signature | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 32.5117 | 587343 |
| dubbo | package_dependency | graphrag | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 58.4532 | 587343 |
| dubbo | package_dependency | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 34.4912 | 587343 |
| guava | class_interaction | graphrag | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 70.2493 | 964663 |
| guava | class_interaction | heuristic | 3 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0 | 1.0000 | 41.9528 | 964663 |
| guava | method_signature | graphrag | 3 | 1.0000 | 1.0000 | 0.9167 | 1.0000 | 0 | 0.6944 | 116.0854 | 964663 |
| guava | method_signature | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 45.4572 | 964663 |
| guava | package_dependency | graphrag | 1 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 118.3963 | 964663 |
| guava | package_dependency | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 52.7252 | 964663 |
| junit5 | class_interaction | graphrag | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 20.5922 | 152225 |
| junit5 | class_interaction | heuristic | 3 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0 | 1.0000 | 8.2604 | 152225 |
| junit5 | method_signature | graphrag | 3 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 0 | 1.0000 | 10.6913 | 152225 |
| junit5 | method_signature | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 8.5110 | 152225 |
| junit5 | package_dependency | graphrag | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 40.5878 | 152225 |
| junit5 | package_dependency | heuristic | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 0.6667 | 9.4085 | 152225 |

## Interpretation

This experiment is RQ4 external-validity evidence. It shows whether the
same split protocol, verifier gate, exported run-local rule library, and
held-out proof-status evaluation can be reused across additional typed
Java fact ecosystems. It should not be presented as semantic completeness
or as a replacement for the main Spring query-level benchmark.
