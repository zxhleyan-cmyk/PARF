# Counterfactual Engine-Reuse Probe Summary

This table compares the original counterfactual evaluator with the optimized
engine-reuse evaluator.  The optimization reuses the same bounded
backward-chaining engine and changes only the set of excluded EDB facts during
counterfactual reruns.  It does not add fallback rules, assisted priors, or
debug-repair logic.

| Benchmark | Target | Queries | Critical fact rate | Alternative fact rate | All-selected alternative rate | Old mean sec/query | Engine-reuse mean sec/query |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spring xlarge3 | canCallClass | 3 | 0.667 | 0.333 | 0.333 | 16.608 | 3.139 |
| Spring xlarge3 | isAllowedToUse | 3 | 0.111 | 0.889 | 0.667 | 18.826 | 3.007 |
| Spring xlarge3 | overridesMethod | 3 | 1.000 | 0.000 | 0.000 | 19.234 | 3.156 |
| TEAMMATES clean9 | overridesMethod/xlarge | 3 | 1.000 | 0.000 | 0.000 | n/a | 0.077 |

Result files:

- `results/spring_xlarge3/spring_nshrl_canCallClass__counterfactual_eval_probe3_engine_reuse.json`
- `results/spring_xlarge3/spring_nshrl_isAllowedToUse__counterfactual_eval_probe3_engine_reuse.json`
- `results/spring_xlarge3/spring_nshrl_overridesMethod__counterfactual_eval_probe3_engine_reuse.json`
- `results/teammates_clean9/overridesMethod__xlarge__clean__counterfactual_eval_engine_reuse_probe3.json`

