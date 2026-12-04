# PARF Python Package-Slice Compile/Run Matrix

- Generated at: `2026-06-30T10:58:03.686026+00:00`
- Source root: `<artifact-root>/PARF/src/para`
- Modules: `23`
- Import edges: `72`
- Workloads passed: `4/4`

| Workload | Seed modules | Selected modules | Compile | Runtime | Overall | Omission necessity |
|---|---|---:|---:|---:|---:|---:|
| `prolog_parse` | `para.prolog` | `11` | `True` | `True` | `True` | `1/1` |
| `evaluate_rule` | `para.evaluate`, `para.models` | `11` | `True` | `True` | `True` | `2/2` |
| `graph_rag_generator` | `para.graph_rag`, `para.models` | `12` | `True` | `True` | `True` | `2/2` |
| `proof_strategy_agent` | `para.proof_strategy_agent` | `12` | `True` | `True` | `True` | `1/1` |

## Per-Workload Evidence

### `prolog_parse`

- Proof interpretation: workload uses Prolog parser APIs and their package initialization dependencies.
- Selected modules: `para.__init__`, `para.bias`, `para.display`, `para.evaluate`, `para.explain`, `para.graph_patterns`, `para.guidance`, `para.models`, `para.pipeline`, `para.popper_runner`, `para.prolog`
- Runtime excerpt: `OK prolog_parse a b`

| Omitted module | Compile | Runtime | First failed stage | Necessity supported |
|---|---:|---:|---|---:|
| `para.prolog` | `True` | `False` | `runtime` | `True` |

### `evaluate_rule`

- Proof interpretation: workload exercises rule-evaluation data structures and evaluator closure.
- Selected modules: `para.__init__`, `para.bias`, `para.display`, `para.evaluate`, `para.explain`, `para.graph_patterns`, `para.guidance`, `para.models`, `para.pipeline`, `para.popper_runner`, `para.prolog`
- Runtime excerpt: `OK evaluate_rule 1.0`

| Omitted module | Compile | Runtime | First failed stage | Necessity supported |
|---|---:|---:|---|---:|
| `para.evaluate` | `True` | `False` | `runtime` | `True` |
| `para.models` | `True` | `False` | `runtime` | `True` |

### `graph_rag_generator`

- Proof interpretation: workload imports the GraphRAG candidate generator and supporting model/prolog modules.
- Selected modules: `para.__init__`, `para.bias`, `para.display`, `para.evaluate`, `para.explain`, `para.graph_patterns`, `para.graph_rag`, `para.guidance`, `para.models`, `para.pipeline`, `para.popper_runner`, `para.prolog`
- Runtime excerpt: `OK graph_rag_generator 3 7`

| Omitted module | Compile | Runtime | First failed stage | Necessity supported |
|---|---:|---:|---|---:|
| `para.graph_rag` | `True` | `False` | `runtime` | `True` |
| `para.models` | `True` | `False` | `runtime` | `True` |

### `proof_strategy_agent`

- Proof interpretation: workload exercises the verifier-governed ProofStrategy agent planning API.
- Selected modules: `para.__init__`, `para.bias`, `para.display`, `para.evaluate`, `para.explain`, `para.graph_patterns`, `para.guidance`, `para.models`, `para.pipeline`, `para.popper_runner`, `para.prolog`, `para.proof_strategy_agent`
- Runtime excerpt: `OK proof_strategy_agent canCallClass_cold_proof_strategy`

| Omitted module | Compile | Runtime | First failed stage | Necessity supported |
|---|---:|---:|---|---:|
| `para.proof_strategy_agent` | `True` | `False` | `runtime` | `True` |

## Evaluation Scope

Each Python slice includes the original `para.__init__` module and its dependencies to preserve package initialization. The listed slices pass bytecode compilation and runtime checks. Dynamic imports and optional runtime plugins beyond these workloads were not tested.
