# Spring source-entity-disjoint evaluation

This supplement evaluates the three Spring targets with source-entity-disjoint
training and test splits. The first argument of each labeled query is treated
as the source entity. Whole source-entity groups are assigned to one split,
then the original per-seed counts are retained at 50 positive and 100 negative
training examples and 150 positive and 300 negative test examples. The split
manifest records the input and split hashes.

| Target | Seed | Train entities | Test entities | Entity overlap | Test supported recall | Test negative non-support | Test accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `canCallClass` | 0 | 145 | 426 | 0 | 1.000 | 1.000 | 1.000 |
| `canCallClass` | 1 | 143 | 428 | 0 | 1.000 | 1.000 | 1.000 |
| `canCallClass` | 2 | 141 | 430 | 0 | 1.000 | 1.000 | 1.000 |
| `isAllowedToUse` | 0 | 83 | 260 | 0 | 0.860 | 1.000 | 0.953 |
| `isAllowedToUse` | 1 | 84 | 259 | 0 | 0.813 | 1.000 | 0.938 |
| `isAllowedToUse` | 2 | 75 | 268 | 0 | 0.820 | 1.000 | 0.940 |
| `overridesMethod` | 0 | 145 | 430 | 0 | 1.000 | 1.000 | 1.000 |
| `overridesMethod` | 1 | 143 | 432 | 0 | 1.000 | 0.997 | 0.998 |
| `overridesMethod` | 2 | 143 | 432 | 0 | 1.000 | 0.997 | 0.998 |

The first block uses the archived rule library that had already passed the
original training admission. It measures cross-entity replay without selecting
rules using the new test labels. The second block reruns the strict agent
proposal and training verifier on each split with the local Qwen3.8-27B
endpoint, raw schema mode, indexed path plans, compact actions, no symbolic
prior, and a five-path action limit.

The agent rediscovered the same `canCallClass` rule on all three seeds. It also
rediscovered the same import-based `isAllowedToUse` rule, with test recall
matching the archived replay. For `overridesMethod`, the agent selected a
rule with no method-name condition on seeds 0 and 1, producing 80
false-supported negatives out of 300 on each test split. Seed 2 selected a
rule with a method-name condition and produced one false-supported negative.
The archived seed-specific rule libraries contain the full name-and-arity
condition for seed 0, a name-only condition for seed 1, and a name-only
condition under a different variable name for seed 2. They therefore produce
zero, one, and one false-supported negatives, respectively.

An independent evaluator implementing the full reference `overridesMethod`
condition with both method-name and arity equality labels all 450 test queries
as expected on each seed. This evaluator cross-checks the reference condition
from the same extracted facts. It does not replace a source-level Java
semantic oracle.

The results distinguish entity-disjoint replay from entity-disjoint rule
discovery. They do not provide an independent semantic oracle because the
labels and the fact graph come from the archived task construction. The local
run artifacts are under `runs/entity_disjoint_replay/` and
`runs/entity_disjoint_agent/`. The source split and fact hashes are in
`split_manifest.json`.
