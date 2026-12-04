# Negative Near-Miss Stress Summary (2026-06-18)

Definition: a held-out explicit negative is a near miss when it shares either the first or second entity with at least one held-out positive example in the same target/complexity split. This does not retrain PARF and does not add a new rule source; it re-analyzes existing held-out reasoning rows to test whether close negatives are incorrectly SUPPORTED.

| Model / setting | Cases with near-miss negatives | Near-miss negatives | False SUPPORTED | Correct UNSUPPORTED | INCONCLUSIVE | False-support rate |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3.5-27B local | 6 | 150 | 0 | 150 | 0 | 0.000 |
| GPT-4o API | 6 | 150 | 0 | 150 | 0 | 0.000 |
| DeepSeek API | 6 | 150 | 0 | 150 | 0 | 0.000 |
| Gemini 2.5 Pro API | 6 | 150 | 0 | 150 | 0 | 0.000 |

Interpretation: the strict gate and proof-based reasoner do not mark any held-out near-miss negative as SUPPORTED in these TEAMMATES clean9 runs. Rejected cases contribute no false supports because no rule is exported.
