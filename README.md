# PARF replication package

Source code, frozen experiment inputs, model responses, validation records,
summary results and proof replay for the PARF JSS manuscript.

The final strategy-source study contains **216 formal cells** across six
targets and three seeds: 36 symbolic cells and 180 local LLM cells covering
nine models and ten configurations. The baseline batch has 72 cells; the
extension has 144 cells, including the 18-cell Qwen3-8B thinking control.
Pilots and infrastructure recovery records are separately retained.

## Contents

| Directory | Contents |
| --- | --- |
| code | PARF compiler, proposers, verifier, proof engine and extraction tools |
| experiments/run02 | Frozen 72-cell batch, input facts/splits and recovery provenance |
| experiments/run03 | Seven additional models and thinking control, per-model client snapshots with recorded public-path edits, formal results, pilots and final audit |
| experiments/main | Main answer/proof audits, transfer and packaging workloads |
| experiments/jss | Additional disjoint splits, CodeQL, transfer and Codex evidence |
| paper | Final figure assets, data, generation scripts and model references |
| tools | Portable integrity checks, combined replay and fresh-discovery launcher |
| audit | Public transformations, complete formal-cell index, published release checks |
| third_party | Upstream licenses, notices and sources |

## Quick offline checks

Use Linux, Python 3.10 or newer and a JDK providing `java` and `javac`.
Run from the extracted repository root.

```bash
python3 tools/verify_release.py
python3 experiments/main/check_package.py --run --output /tmp/parf-workloads.json
python3 experiments/main/verify_artifact.py
python3 tools/audit_candidates.py --output /tmp/parf-candidates.json
```

## Replay all supported test proofs

No GPU, model download or API key is required. Allow several GB of RAM and
local temporary space. Static graph parsing is outside experiment search
budgets. Run each hash seed in a separate process.

```bash
python3 tools/replay_all.py --seed 1 --output /tmp/parf-replay-1.json
python3 tools/replay_all.py --seed 7 --output /tmp/parf-replay-7.json
python3 tools/replay_all.py --seed 23 --output /tmp/parf-replay-23.json
```

Every run strictly compares each reconstructed result with the stored result,
preserves list ordering and numeric values, and requires **4,068 proofs**
(run02 3,280; GPT-OSS 399; Qwen3-8B thinking 389). It also checks the original
joint hash recorded in `experiments/run03/final_audit/replay-verdict.json`.

## Fresh discovery

Fresh model inference requires separately obtained, frozen model weights and
a vLLM service matching `requirements-inference.txt`. Protocols, weight hashes where recorded, original
server logs, per-model clients and raw HTTP traces are archived. Start from
`python3 tools/fresh_discovery.py --help`. Each invocation writes to a new
output directory and uses the archived training-only sandbox. Linux
`bubblewrap`, `taskset` and an available CPU core are required. CPU affinity
and GPU assignment must be chosen for the target host. The historical launch
scripts preserve the original machine layout and are evidence, not portable
one-command deployment scripts. Greedy model generation can vary across
backend executions; deterministic proof replay is checked independently.

Model weights, API credentials, CodeQL installations and full upstream build
worktrees are external dependencies. Offline proof replay and the 20 bundled
Python/Java workload checks use the packaged inputs. Full extraction, CodeQL
and external builds require the versions and inputs in the source records.

## Provenance and interpretation

`audit/formal_cells.csv` indexes every formal cell, including infrastructure
and HTTP failures. Original failure records and incomplete traces are retained.
Timing scopes differ between serial run02 and shared-node run03. Search time
excludes loading/indexing. Reference labels are frozen, including the audited
self-pairs and inheritance self-loops documented in the manuscript.

Public copies replace personal filesystem roots with `/workspace/`, preserving
suffixes. `audit/PUBLICATION_TRANSFORMATIONS.json` records original and public
hashes for each such edit. Archived hash manifests and `result_sha256` fields
refer to the original frozen bytes; root `SHA256SUMS` verifies published bytes.
Proof/result content used in joint replay is checked against the archived
joint digest. Original experimental results are retained in the research
workspace. Use the root verification tool for the public release.

## License

PARF-authored software and original experiment records are licensed under Apache-2.0. Upstream materials retain
their own terms and attribution. See LICENSE, NOTICE and third_party/README.md.

Four host-specific OpenCV ELF outputs with absolute RUNPATHs are excluded.
Their C++ sources, recorded build results and dependency/omission evidence are
retained. Rebuild the C++ workload executables against a local OpenCV
installation with `python3 tools/build_opencv.py --output /tmp/parf-opencv`.
This builds workload executables and does not rerun dependency pruning.

Java extraction additionally requires `requirements-extraction.txt` and,
for the Neo4j parser, a Neo4j service configured through `NEO4J_URI`,
`NEO4J_USER`, `NEO4J_PASSWORD` and `PARSING_SOURCE_ROOT`.
These optional dependency names are installation guidance; they are not a
claim of the exact historical extractor environment. Frozen facts are
included for byte-identical evaluation without re-extraction.

The submission manuscript remains in the author workspace while CRediT
roles and the future public repository URL await confirmation. Public
figure generation reads only the frozen audits bundled in this checkout.
