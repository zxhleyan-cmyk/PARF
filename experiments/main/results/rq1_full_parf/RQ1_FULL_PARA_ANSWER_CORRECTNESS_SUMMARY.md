# RQ1 Full-PARF Answer Correctness Rerun

This summary records RQ1 results for the complete PARF setting, using project labels `Spring` and `TEAMMATES`.

## Summary

| Project | Cases | Admitted | Test examples | Precision | Recall | Negative non-support | Positive abstention | Accuracy | False-supported negatives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Spring | 3 | 3 | 4050 | 0.999 | 0.941 | 0.999 | 0.059 | 0.980 | 2 |
| TEAMMATES | 9 | 6 | 729 | 0.667 | 0.667 | 1.000 | 0.333 | 0.889 | 0 |

## Selected Cases

| Project | Scope | Target | Selected source | Admitted | Test examples | Precision | Recall | Negative non-support | Positive abstention | Accuracy |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Spring | main | `canCallClass` | Typed-path | 1 | 1350 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| Spring | main | `isAllowedToUse` | Typed-path | 1 | 1350 | 1.000 | 0.824 | 1.000 | 0.176 | 0.941 |
| Spring | main | `overridesMethod` | GraphRAG | 1 | 1350 | 0.996 | 1.000 | 0.998 | 0.000 | 0.999 |
| TEAMMATES | mid | `canCallClass` | GraphRAG | 1 | 120 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| TEAMMATES | small | `canCallClass` | GraphRAG | 0 | 120 | 0.000 | 0.000 | 1.000 | 1.000 | 0.667 |
| TEAMMATES | xlarge | `canCallClass` | GraphRAG | 1 | 120 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| TEAMMATES | mid | `isAllowedToUse` | GraphRAG | 1 | 3 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| TEAMMATES | small | `isAllowedToUse` | GraphRAG | 1 | 3 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| TEAMMATES | xlarge | `isAllowedToUse` | GraphRAG | 1 | 3 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |
| TEAMMATES | mid | `overridesMethod` | GraphRAG | 0 | 120 | 0.000 | 0.000 | 1.000 | 1.000 | 0.667 |
| TEAMMATES | small | `overridesMethod` | GraphRAG | 0 | 120 | 0.000 | 0.000 | 1.000 | 1.000 | 0.667 |
| TEAMMATES | xlarge | `overridesMethod` | GraphRAG | 1 | 120 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 |

## Interpretation

- Spring shows the main full-PARF answer-correctness result over verifier-selected sources.
- TEAMMATES shows a smaller-project boundary: full-PARF selects the best available deterministic source, admits 6/9 cases, and leaves unsupported accepted evidence as INCONCLUSIVE rather than producing false support.
- The result should be used in RQ1 as answer correctness plus conservative abstention evidence, while detailed source comparisons remain RQ3 evidence.
