# Spring xlarge3 Full Reasoning Evaluation

This table reports normal query-time reasoning on all labeled Spring xlarge3
examples.  Each task contains 200 positive and 400 negative examples.  The
reasoner uses the frozen DeepSeek strict-agentic rule library and a shared
task-level reasoning engine.  No deterministic fallback, assisted prior, or
debug repair mode is enabled.

| Target | Examples | Supported precision | Supported recall | Unsupported recall | Inconclusive rate | Three-valued accuracy | Supported positives | Supported negatives | Inconclusive positives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| canCallClass | 600 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 200 | 0 | 0 |
| isAllowedToUse | 600 | 1.000 | 0.835 | 1.000 | 0.055 | 0.945 | 167 | 0 | 33 |
| overridesMethod | 600 | 1.000 | 0.925 | 1.000 | 0.025 | 0.975 | 185 | 0 | 15 |

Runtime recorded inside the reasoner excludes one-time task parsing and CLI
startup.  Per-task shared engine construction takes about 3 seconds, while
proof search over all 600 examples is sub-second to low-single-second:

| Target | Shared engine build sec | Proof/eval total sec | Mean proof/eval sec/example |
|---|---:|---:|---:|
| canCallClass | 3.097 | 0.242 | 0.0004 |
| isAllowedToUse | 2.966 | 1.229 | 0.0020 |
| overridesMethod | 3.140 | 0.055 | 0.0001 |

Result files:

- `results/spring_xlarge3/spring_nshrl_canCallClass__reason_eval_full_engine_reuse.json`
- `results/spring_xlarge3/spring_nshrl_isAllowedToUse__reason_eval_full_engine_reuse.json`
- `results/spring_xlarge3/spring_nshrl_overridesMethod__reason_eval_full_engine_reuse.json`

