# Cross-Language Transfer Evidence Report

This document is a self-contained explanation of the RQ4 external-validity
experiment over one large Python project and one large C++ project. It can be
shared with another reader without requiring the auxiliary CSV/JSON files,
unless they want to audit individual rows.

## 1. Purpose

The existing transfer evidence in the paper is mainly Java-centered. This
experiment asks whether the same proof-status contract can be reused when the
project facts come from non-Java ecosystems.

Validated claim:

```text
If a new ecosystem exposes typed facts, PARF's proof-status protocol can
evaluate supported positive queries and constructed non-support queries without
being tied to the Java extractor.
```

The experiment is intended for RQ4, Transfer and Extensibility. It is not a
replacement for RQ1 held-out effectiveness, RQ2 proof-tree audit, or RQ3
strategy-source ablation.

## 2. Projects And Rationale

| Project | Language | Why selected |
|---|---|---|
| Django | Python | A mature, standard, large Python framework with clear package/module/import structure. |
| LLVM | C++ | A mature, standard, large C++ infrastructure project with rich component/include/type structure. |

These projects were chosen to test whether the proof contract survives outside
the Java package/class/method world. Django stresses Python module/import and
runtime-boundary issues; LLVM stresses C++ include/component structure and
macro/template boundaries.

## 3. Environment

The experiment was run in the local repository workspace:

```text
<artifact-root>
```

Recorded environment:

```text
OS: Linux kq 6.8.0-124-generic #124~22.04.1-Ubuntu SMP PREEMPT_DYNAMIC Tue May 26 21:05:19 UTC x86_64
Python: Python 3.13.13
Git: git version 2.34.1
Network: source snapshots downloaded through the user-approved 10808 proxy
```

No LLVM build is performed. The C++ part is a static typed-fact transfer
experiment over a sparse source checkout.

## 4. Source Acquisition

The source snapshots were downloaded through the approved proxy port 10808.

```bash
git -c http.proxy=http://127.0.0.1:10808 \
    -c https.proxy=http://127.0.0.1:10808 \
    clone --depth 1 https://github.com/django/django.git \
    paper_reasoning/applications/cross_language_transfer_suite/external/django

git -c http.proxy=http://127.0.0.1:10808 \
    -c https.proxy=http://127.0.0.1:10808 \
    clone --depth 1 --filter=blob:none --sparse \
    https://github.com/llvm/llvm-project.git \
    paper_reasoning/applications/cross_language_transfer_suite/external/llvm-project

git -C paper_reasoning/applications/cross_language_transfer_suite/external/llvm-project \
    -c http.proxy=http://127.0.0.1:10808 \
    -c https.proxy=http://127.0.0.1:10808 \
    sparse-checkout set llvm/include llvm/lib
```

Fixed snapshots:

| Project | Checkout path | Commit |
|---|---|---|
| Django | `external/django` | `7b09ce8280ef9cdf4922a83c4119c80b868e4304` |
| LLVM | `external/llvm-project` | `42b46452f0c539f9dd3638d25e792eb7368cff72` |

## 5. Experiment Artifacts

Experiment root:

```text
paper_reasoning/applications/cross_language_transfer_suite
```

Main runner:

```text
run_cross_language_transfer_matrix.py
```

Primary outputs:

| Artifact | Purpose |
|---|---|
| `results/CROSS_LANGUAGE_TRANSFER_EXPERIMENT_REPORT.md` | This self-contained explanation. |
| `results/cross_language_transfer_matrix/cross_language_transfer_summary.md` | Human-readable result matrix. |
| `results/cross_language_transfer_matrix/cross_language_transfer_rows.csv` | Per-query result rows. |
| `results/cross_language_transfer_matrix/cross_language_transfer_report.json` | Full machine-readable report. |
| `results/cross_language_transfer_matrix/cross_language_project_metrics.csv` | Project-level scale and density metrics. |
| `results/cross_language_transfer_matrix/cross_language_family_metrics.csv` | Family-level support and false-support metrics. |

Re-run command:

```bash
python paper_reasoning/applications/cross_language_transfer_suite/run_cross_language_transfer_matrix.py
```

## 6. Extraction Process

The experiment uses conservative language-specific extractors.

### Django Extractor

Django is parsed with Python's standard `ast` module. The extractor records:

```text
module
package
module -> imported module
module -> class
module -> function
class -> base class
function -> imported module call
dynamic import boundary signal
```

Dynamic imports, monkey patching, runtime decorators, and plugin loading are
not converted into supported facts. They are counted as boundary signals when
visible.

### LLVM Extractor

LLVM is parsed conservatively from a sparse checkout containing:

```text
llvm/include
llvm/lib
```

The extractor records:

```text
component
component -> file
file -> included header provider
component -> component dependency
component -> type declaration
macro or conditional-compilation boundary signal
```

The C++ extractor intentionally avoids claiming full C++ semantic parsing. It
does not expand macros, instantiate templates, resolve conditional
compilation, or materialize generated headers.

## 7. Validation Protocol

The runner creates positive and constructed-negative query checks over six
relation families.

For Django:

| Family | Positive support path | Constructed negative |
|---|---|---|
| Module dependency | `importsModule(A,B)` | reversed or unrelated module pair without import evidence |
| Class interaction | class in module A + class in module B + `importsModule(A,B)` | class pair without module-import support |
| Function-module dependency | function in module A + imported-module call + module import | function paired with unsupported module |

For LLVM:

| Family | Positive support path | Constructed negative |
|---|---|---|
| Component dependency | component A includes a header provider from component B | reversed or unrelated component pair |
| File include provider | file belongs to component A + include resolves to provider B | file paired with unsupported provider |
| Component-type use | component A depends on B + type declared in B | component paired with type from unsupported component |

Status rule:

```text
SUPPORTED: a complete typed fact path exists.
INCONCLUSIVE: no complete typed fact path exists.
```

The validation objective is:

```text
all positive queries should be SUPPORTED;
all constructed negatives should remain INCONCLUSIVE.
```

## 8. Scale And Density

| Project | Language | Files | Structural units | Dependency edges | Units/file | Edges/file | Boundary signals |
|---|---|---:|---:|---:|---:|---:|---:|
| Django | Python | 908 | 10,397 | 9,053 | 11.45 | 9.97 | 43 |
| LLVM | C++ | 6,270 | 15,760 | 15,880 | 2.51 | 2.53 | 558 |

Definitions:

- `Structural units` counts extracted modules/components, classes/types, and
  functions where available.
- `Dependency edges` counts import/include/dependency/call-like typed edges
  used by the proof-status checks.
- `Units/file` and `Edges/file` make the table easier to compare across
  languages with very different file organization.
- `Boundary signals` counts visible constructs that the conservative extractor
  does not treat as support, such as dynamic Python imports or C++ macro and
  conditional-compilation regions.

## 9. Results

### Project-Level Validation

| Project | Language | Families | Queries | Positive support | False-supported negatives | Result |
|---|---|---:|---:|---:|---:|---|
| Django | Python | 3 | 62 | 36/36 (100.0%) | 0/26 (0.0%) | pass |
| LLVM | C++ | 3 | 55 | 36/36 (100.0%) | 0/19 (0.0%) | pass |

### Family-Level Validation

| Project | Language | Family | Queries | Positives | Negatives | Support rate | False-support rate | Result |
|---|---|---|---:|---:|---:|---:|---:|---|
| Django | Python | module dependency | 23 | 12/12 | 0/11 | 100.0% | 0.0% | pass |
| Django | Python | class interaction | 17 | 12/12 | 0/5 | 100.0% | 0.0% | pass |
| Django | Python | function-module dependency | 22 | 12/12 | 0/10 | 100.0% | 0.0% | pass |
| LLVM | C++ | component dependency | 22 | 12/12 | 0/10 | 100.0% | 0.0% | pass |
| LLVM | C++ | file include provider | 18 | 12/12 | 0/6 | 100.0% | 0.0% | pass |
| LLVM | C++ | component-type use | 15 | 12/12 | 0/3 | 100.0% | 0.0% | pass |

Aggregate:

```text
2 non-Java projects
2 additional languages: Python and C++
117 unique query checks
72/72 supported positives
0/45 false-supported constructed negatives
overall pass: True
```

## 10. What The Results Validate

The experiment validates:

- Cross-language fact extraction can be mapped into PARF-style typed facts.
- Positive dependency-style facts can produce `SUPPORTED` status through
  explicit fact paths.
- Constructed near-miss negatives stay `INCONCLUSIVE`, so the interface remains
  conservative instead of manufacturing support.
- RQ4's extensibility claim is stronger because it now covers Java, Python, and
  C++ fact ecosystems.

The experiment does not validate:

- full Python runtime semantics;
- full C++ macro/template semantics;
- LLVM build or runtime packaging;
- RQ1 held-out recall over a manually labeled benchmark;
- RQ2 proof-tree audit over sampled materialized derivations;
- RQ3 strategy-source ablation.

## 11. Extraction Scope

- Django dynamic imports, monkey patching, runtime decorators, and plugin
  loading remain explicit boundary cases.
- LLVM macro expansion, template instantiation, conditional compilation, and
  generated headers are not claimed as complete.
- Negative cases are constructed non-support checks, not exhaustive semantic
  negatives.
- These results are part of RQ4.
- The sparse LLVM checkout is intentional: it keeps the experiment reproducible
  and focused on static typed facts, not full LLVM build cost.

## 12. Summary

```text
To test whether transfer depends on Java-specific extractors, we add a
cross-language extractor-transfer probe over Django and LLVM. The probe parses
908 Python files and 6,270 C++ files into typed module/import and
include/component facts, respectively. Across six relation families, the same
proof-status protocol supports 72/72 positive queries and produces 0/45
false-supported constructed negatives, strengthening RQ4's external-validity
claim while leaving dynamic Python behavior and C++ macro/template semantics as
explicit boundaries.
```
