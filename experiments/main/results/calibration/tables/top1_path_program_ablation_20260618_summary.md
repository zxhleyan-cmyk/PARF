# Top-1 Path-Program Ablation, 2026-06-18

This controlled ablation keeps the strict PARF agentic protocol unchanged
except for one parameter: `--agent-max-path-queries 1`.  The final protocol
allows up to five executable `path_queries` in one Planner/Refiner action.

The purpose is to test whether the path-program portfolio matters without
introducing deterministic fallback, direct-LLM rule candidates, assisted
symbolic priors, or debug repair.

## Protocol

- Project: Spring Framework xlarge3.
- Split: seed 0, 50 positive / 100 negative train examples and 150 positive /
  300 negative held-out test examples.
- Model: local Qwen3.5-27B.
- Strict settings: indexed-plan-only, compact actions, raw schema profile,
  no symbolic prior, no deterministic fallback.
- Acceptance threshold: `min_f1 = 0.8`.

## Results

| Task | Top-1 Learn F1 | Top-1 Reason Acc. | Top-1 Precision | Top-1 Recall | Final Top-5 Recall | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| `canCallClass` | 0.810 | 0.896 | 1.000 | 0.687 | 1.000 | Portfolio fixes a conservative single-path import rule by allowing the method-call path to compete. |
| `isAllowedToUse` | 0.936 | 0.940 | 1.000 | 0.820 | 0.820 | Portfolio does not change the conservative boundary; remaining positives stay `INCONCLUSIVE`. |
| `overridesMethod` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | A single typed inheritance/signature path is sufficient. |

## Key Trace

For `canCallClass`, top-1 selected:

```prolog
canCallClass(A,B) :- importsClass(A,B).
```

This rule is precise but too narrow on the train split (`precision=1.0`,
`recall=0.68`, `F1=0.810`).  The final top-5 protocol includes the method-call
path in the same Planner action:

```prolog
canCallClass(A,B) :- containsMethod(A,V1), callsMethod(V1,V2), containsMethod(B,V2).
```

The symbolic verifier selects the method-call rule (`precision=1.0`,
`recall=1.0`, `F1=1.0`).  This supports the claim that the path-program
portfolio is a useful single-action candidate set, not a fallback channel.

## Result Files

- `results/top1_path_program_ablation_archived/qwen27b/`
- `results/learn_then_reason_spring_agentic_portfolio_v1_archived/qwen27b/`

