# Spring xlarge3 Proof Trace Audit Summary

This audit materializes proof traces for held-out Spring xlarge3 test queries
using only the seed-0 split-learned rule libraries.  Each EDB fact mentioned in
the proof tree is checked against the corresponding held-out test task's
`bk.pl`.  The audit does not use historical full-task rule libraries, fallback
rules, assisted priors, or debug repair.

| Target | Sampled queries | Decisions | Proof trees | EDB fact mentions | Audit errors | Audit warnings | Shared engine build sec | Total materialization sec |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| canCallClass | 10 | 10 SUPPORTED | 12 | 36 | 0 | 0 | 2.851 | 2.859 |
| isAllowedToUse | 10 | 8 SUPPORTED, 2 INCONCLUSIVE | 24 | 72 | 0 | 0 | 2.848 | 2.888 |
| overridesMethod | 10 | 10 SUPPORTED | 10 | 70 | 0 | 0 | 3.140 | 3.145 |

Interpretation:

- All audited EDB fact mentions are present in the held-out test task BK files.
- `isAllowedToUse` includes two INCONCLUSIVE sampled positives, matching the
  conservative boundary observed in the main split-learned reasoning result.
- Shared engine construction is the dominant cost; individual proof
  materialization is millisecond-scale after the task graph and rule library are
  loaded.

Result directories:

- `results/proof_trace_audit/spring_canCallClass_seed0_fast/`
- `results/proof_trace_audit/spring_isAllowedToUse_seed0_fast/`
- `results/proof_trace_audit/spring_overridesMethod_seed0_fast/`
