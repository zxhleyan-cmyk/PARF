# Refiner and Conservative Planning Examples, 2026-06-18

This table records three examples from the strict-agentic traces. It compares
candidate rules, verifier feedback, and held-out recall. These examples do not
measure an overall Refiner repair rate.

## Qualitative Examples

| Case | Trigger / feedback | First candidate | Refiner / portfolio behavior | Outcome | Interpretation |
|---|---|---|---|---|---|
| Qwen3.5-27B top-1 `canCallClass` | `too_specific`, precision 1.000, recall 0.680 | `canCallClass(A,B) :- importsClass(A,B).` | Refiner was invoked but repeated the narrow import path under the top-1 action limit. | Held-out recall stayed 0.687. | Refinement did not improve recall in this run. |
| Qwen3.5-27B top-5 `canCallClass` | Same strict protocol, multiple path programs in one action | Import path and method-call path compete under the same verifier. | The verifier selected `containsMethod(A,V1), callsMethod(V1,V2), containsMethod(B,V2)`. | Held-out recall reached 1.000. | Portfolio evidence: multiple executable paths in one action fix a conservative plan without fallback. |
| DeepSeek `overridesMethod` targeted rerun | Earlier strict result had recall 0.913 | Inheritance/signature family was present but underconstrained or too narrow. | The final path-program portfolio exposed the inherited-method signature rule using `inheritsClass`, `methodName`, and `methodArity`. | Held-out recall reached 1.000. | Qualitative repair evidence for the path-program contract; not a direct Refiner-only ablation. |

## Interpretation

The top-1 run repeated the import-only rule after feedback. The top-5 run
included a method-call path that the verifier selected, increasing held-out
recall from 0.687 to 1.000. These runs show the benefit of the additional
candidates; they do not isolate the effect of Refiner.

## Result Files

- `results/top1_path_program_ablation_archived/qwen27b/`
- `results/learn_then_reason_spring_agentic_portfolio_v1_archived/qwen27b/`
- `results/portfolio_targeted_badcases_archived/deepseek/`
