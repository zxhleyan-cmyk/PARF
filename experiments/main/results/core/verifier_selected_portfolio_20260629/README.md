# Verifier-Selected Portfolio Check (2026-06-29)

This directory contains a small deterministic analysis over the unified rerun
matrix. It does not call any API and does not use held-out labels for source
selection.

Purpose:
- Clarify that the rows named `strategy-agent`, `GraphRAG`, and `Typed-path` in the
  paper isolate individual strategy sources.
- Evaluate a deployment-style PARF portfolio that selects among admitted
  sources using only train-side verifier evidence.
- Show that the full verifier-governed portfolio avoids the low-complexity
  weakness of the isolated agent source while preserving the agent's advantage
  on cross-level composition.

Selection policy:
- Candidate sources are the rows in
  `../unified_rerun_20260627/unified_core_matrix.csv`.
- For each target and seed, keep only verifier-admitted sources.
- Select the source with the highest train F1.
- Break exact ties deterministically by preferring `typed_heuristic`,
  then `graphrag`, then `proof_strategy`.
- Report held-out metrics only after selection.

Main result:
- `canCallClass`: selects `typed_heuristic`, 3/3 admitted, held-out recall 1.000.
- `isAllowedToUse`: selects `typed_heuristic`, 3/3 admitted, held-out recall
  0.824, matching all admitted sources on this target.
- `overridesMethod`: selects `graphrag`, 3/3 admitted, held-out recall 1.000.
- `packageCallDependency`: selects `proof_strategy`, 3/3 admitted, held-out
  recall 1.000.

Interpretation:
- The isolated `strategy-agent` source is intentionally reported as an ablation.
- The complete PARF framework is a verifier-governed portfolio over replaceable
  strategy sources.
- Different targets select different sources. The strategy agent supplies
  the selected admitted strategy when
  cross-level evidence must combine package containment, class imports, method
  containment, and method calls.

Files:
- `verifier_selected_by_seed.csv`: selected source per target and seed.
- `verifier_selected_summary.csv`: aggregate portfolio result.
