# TEAMMATES clean9 Strict-Agentic Portfolio, 2026-06-18

This table reports a supplemental strict-agentic PARF run on TEAMMATES clean9
with the local Qwen3.5-27B model.  The protocol matches the Spring strict
agentic setup: indexed-plan-only execution, compact actions, raw schema
profile, no symbolic prior, no deterministic fallback, and no direct-LLM rule
candidate channel.

The first sandboxed attempt could not access the local LLM endpoint
(`Operation not permitted`).  Those access-failure logs are archived under
`results/teammates_clean9_agentic_portfolio_qwen27b_archived/_local_access_failed_logs/`
and are not model-quality evidence.  The table below reports the successful
non-sandboxed rerun.

## Results

| Target | Complexity | Learn status | Learn F1 | Exported rules | Test accuracy | Supported precision | Supported recall | Inconclusive rate |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `isAllowedToUse` | small | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 |
| `isAllowedToUse` | mid | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 |
| `isAllowedToUse` | xlarge | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 |
| `canCallClass` | small | candidate_rejected | 0.255 | 0 | 0.667 | 0.000 | 0.000 | 0.333 |
| `canCallClass` | mid | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 |
| `canCallClass` | xlarge | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 |
| `overridesMethod` | small | candidate_rejected | n/a | 0 | 0.667 | 0.000 | 0.000 | 0.333 |
| `overridesMethod` | mid | candidate_rejected | n/a | 0 | 0.667 | 0.000 | 0.000 | 0.333 |
| `overridesMethod` | xlarge | ok | 1.000 | 1 | 1.000 | 1.000 | 1.000 | 0.000 |

## Aggregate

| Metric | Value |
|---|---:|
| Accepted cases | 6/9 |
| Mean test accuracy | 0.889 |
| Cases with false support | 0/9 |
| Rejected-case behavior | positives remain `INCONCLUSIVE`, matching the no-rule baseline |

## Interpretation

The strict-agentic Qwen3.5-27B run matches the deterministic TEAMMATES clean9
acceptance pattern: 6/9 accepted cases and conservative rejection on the same
hard small/mid cases.  This is supplemental evidence that strict path-program
planning remains usable on small projects, but the main agentic scalability
evidence remains Spring xlarge3.

## Result Directory

- `results/teammates_clean9_agentic_portfolio_qwen27b_archived/`

