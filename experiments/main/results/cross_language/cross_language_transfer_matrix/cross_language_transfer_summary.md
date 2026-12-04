# Cross-Language Typed-Fact Transfer Matrix

- Generated at: `2026-06-30T12:04:22.664029+00:00`
- Overall pass: `True`
- Projects: `2`
- Query checks: `117`
- Positive support: `72/72` (100.0%)
- False-supported negatives: `0/45` (0.0%)

## Source Snapshots

| Project | Language | Commit | Files | Units | Edges | Units/file | Edges/file | Boundaries |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `Django` | `Python` | `7b09ce8280ef` | `908` | `10,397` | `9,053` | `11.45` | `9.97` | `43` |
| `LLVM` | `C++` | `42b46452f0c5` | `6,270` | `15,760` | `15,880` | `2.51` | `2.53` | `558` |

## Project-Level Validation

| Project | Language | Families | Queries | Positive support | False-supported negatives | Result |
|---|---|---:|---:|---:|---:|---:|
| `Django` | `Python` | `3` | `62` | `36/36` (100.0%) | `0/26` (0.0%) | `pass` |
| `LLVM` | `C++` | `3` | `55` | `36/36` (100.0%) | `0/19` (0.0%) | `pass` |

## Family-Level Matrix

| Project | Language | Family | Queries | Positives | Negatives | Support rate | False-support rate | Pass |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `Django` | `Python` | `class_interaction` | `17` | `12/12` | `0/5` | `100.0%` | `0.0%` | `pass` |
| `Django` | `Python` | `function_module_dep` | `22` | `12/12` | `0/10` | `100.0%` | `0.0%` | `pass` |
| `Django` | `Python` | `module_dep` | `23` | `12/12` | `0/11` | `100.0%` | `0.0%` | `pass` |
| `LLVM` | `C++` | `component_dep` | `22` | `12/12` | `0/10` | `100.0%` | `0.0%` | `pass` |
| `LLVM` | `C++` | `component_type_use` | `15` | `12/12` | `0/3` | `100.0%` | `0.0%` | `pass` |
| `LLVM` | `C++` | `file_include_provider` | `18` | `12/12` | `0/6` | `100.0%` | `0.0%` | `pass` |

## Aggregate Interpretation

- Supported positives: `72/72` (100.0%)
- False-supported constructed negatives: `0/45` (0.0%)
- Generated metric CSVs: `cross_language_project_metrics.csv`, `cross_language_family_metrics.csv`

The experiment validates cross-language extractor transfer: Python module/import facts and C++ include/component facts can be mapped into the same proof-status protocol used by the Java transfer matrix. It is an external-validity check for RQ4, not a full semantic parser benchmark.

## Boundaries

- Django is parsed with Python `ast`; dynamic imports, monkey patching, runtime decorators, and plugin loading remain boundary cases.
- LLVM is parsed conservatively from sparse `llvm/include` and `llvm/lib` checkout paths, `#include` directives, and declaration patterns; macro expansion, template instantiation, conditional compilation, and generated headers are not claimed as complete.
- The result checks proof-status transfer and false-support control over constructed negatives. It does not replace the RQ1 held-out query protocol, RQ2 proof-tree audit, or RQ3 strategy-source ablation.
