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

## Reproduce paper figures and tables

Export the numerical contents of Tables 7 and 8 from the frozen cell index
and audits using the Python standard library.

```bash
python3 tools/reproduce_paper.py --output /tmp/parf-paper-tables
```

To regenerate Figures 1, 4, 6 and 7 alongside both table CSV files, install
the optional plotting dependencies and select a new output directory.

```bash
python3 -m pip install -r requirements-figures.txt
python3 tools/reproduce_paper.py --output /tmp/parf-paper --figures
```

| Paper item | Generated file | Figure script or numerical inputs |
| --- | --- | --- |
| Table 7 | `table7.csv` | `audit/formal_cells.csv`, run02 matrix and run03 formal traces |
| Table 8 | `table8.csv` | run02 behavior audit, run03 candidate/timing audit and failure CSV |
| Figure 1 | `fig_intro_evidence.pdf` | `paper/figures/gen_fig_intro_evidence.py` |
| Figure 4 | `fig_evaluation_design_map.pdf` | `paper/figures/gen_fig_evaluation_design_map.py` |
| Figure 6 | `fig_unified_matrix.pdf` | `paper/figures/gen_fig_unified_matrix.py` |
| Figure 7 | `fig_agent_strategy.pdf` | `paper/figures/gen_fig_agent_strategy.py` |

The table exports retain full numerical precision, use empty fields for
unevaluated entries and preserve the distinction between complete traces
and early exits. The manuscript applies its displayed rounding and LaTeX
formatting to these values. Figure 4 summarizes study links from its
explicit layout specification. Generated files go into the requested output
directory, preserving all bundled evidence.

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

## Optional rebuilds and re-extraction

Four host-specific OpenCV ELF outputs with absolute RUNPATHs are excluded.
Their C++ sources, recorded build results and dependency/omission evidence are
retained. Rebuild the C++ workload executables against a local OpenCV installation.

```bash
python3 tools/build_opencv.py --output /tmp/parf-opencv
```

This command compiles workload executables. Dependency pruning is covered by
the archived experiment records and requires the upstream build environment.

Java extraction additionally requires `requirements-extraction.txt` and,
for the Neo4j parser, a Neo4j service configured through `NEO4J_URI`,
`NEO4J_USER`, `NEO4J_PASSWORD` and `PARSING_SOURCE_ROOT`. These optional
dependencies provide installation guidance. The retained records document
the historical extractor environment where available. Frozen facts support
byte-identical evaluation independently of re-extraction.

Public figure generation under `paper/` reads only the frozen audits bundled
in this repository.

## License

PARF-authored software and original experiment records are licensed under
Apache-2.0. Upstream materials retain their own terms and attribution.
See `LICENSE`, `NOTICE` and `third_party/README.md`.
