# Dependency Packaging Application Evidence Report

Generated for the PARF proof-guided dependency-packaging application direction.

## Scope

This report keeps only the large, separable packages that provide strong
evidence for the dependency packaging claim. The earlier PARF Python and
Apache Commons CLI probes are excluded from the paper-facing evidence set
because they are too small or too close to the implementation itself.

Supported claim:

```text
PARF-style typed dependency facts can produce proof-guided reduced dependency
slices that are validated by compile, link, runtime, and omission checks on
large real-world packages.
```

The checks measure whether the slices run the selected workloads and whether
removing a retained dependency breaks them, using the recorded checkout,
build configuration, platform, and inputs. Global package minimality was not
evaluated.

## Evidence Summary

| Ecosystem | Package | Scale | Experiment | Result |
|---|---|---:|---|---|
| C/C++ | OpenCV | 312 MB source tree | Full source dependency slicing | 484 EDB facts, 3 accepted rules, train/held-out F1 1.000, source-level reduction 80.8%. |
| C/C++ | OpenCV | 65.34 MB validated install | Base build/link/runtime package | 7/7 validation stages passed: configure, build, install, app configure, app build, JPEG smoke, binary/runtime checks. |
| C/C++ | OpenCV | 4 workload slices | Workload-specific package matrix | 4/4 workloads passed compile/link/runtime and binary/runtime closure checks. |
| C/C++ | OpenCV | 10 module deletions | Workload leave-one-out | 10/10 retained-module omissions failed at compile/link as expected. |
| Java | Guava | 610 Java files, 18 packages | Large package-slice compile/run matrix | 3/3 workload slices compiled and ran: base strings, collections, hashing. |
| Java | Guava | 15 package deletions | Package leave-one-out | 15/15 retained-package omissions failed, supporting package necessity for the workloads. |
| Java | Fastjson2 core | 468 Java files, 20 packages | Large package-slice compile/run matrix | 2/2 workload slices compiled and ran: parse/object and filter serialization. |
| Java | Fastjson2 core | 34 package deletions | Package leave-one-out | 34/34 retained-package omissions failed, supporting package necessity for the workloads. |

Aggregate scale:

```text
3 large packages: OpenCV, Guava, Fastjson2 core
2 implementation ecosystems: C/C++ and Java
9 workload-specific compile/link/run validations
59 omission validations
7 OpenCV base build/link/runtime validation stages
```

## How To Read This Report

This document is intended to be self-contained for explaining the experiment
to another reader. The reader should be able to understand:

- what claim is being validated;
- which packages are included and why smaller probes are excluded;
- how dependency slices are constructed and validated;
- what each result means;
- which caveats prevent over-claiming global minimality.

The auxiliary result files are not needed for the high-level explanation.
They are only needed when a reviewer wants to audit individual command logs,
generated stubs, JSON records, or CSV rows.

## Reproduction Entry Points

Run the main evidence experiments from the repository root:

```bash
python paper_reasoning/applications/dependency_packaging_suite/run_opencv_workload_matrix.py
python paper_reasoning/applications/dependency_packaging_suite/run_opencv_workload_omission_matrix.py
python paper_reasoning/applications/dependency_packaging_suite/run_large_java_package_matrix.py
```

The OpenCV runners reuse the existing validated minimal OpenCV install under:

```text
paper_reasoning/applications/opencv_packaging_validation/results/para_minimal/opencv_install
```

The large Java runner reads local source checkouts under:

```text
finetune_candidate_model/real_projects/sources/guava/guava/src
finetune_candidate_model/real_projects/sources/fastjson2/core/src/main/java
```

## Evidence Artifact Map

| Purpose | Artifact |
|---|---|
| Main human-readable report | `applications/dependency_packaging_suite/results/DEPENDENCY_PACKAGING_EXPERIMENT_REPORT.md` |
| Compact machine-readable summary | `applications/dependency_packaging_suite/results/dependency_packaging_evidence_summary.csv` |
| OpenCV workload matrix | `applications/dependency_packaging_suite/results/opencv_workload_matrix/opencv_workload_matrix_summary.md` |
| OpenCV omission matrix | `applications/dependency_packaging_suite/results/opencv_workload_omission_matrix/opencv_workload_omission_summary.md` |
| Guava/Fastjson2 Java matrix | `applications/dependency_packaging_suite/results/large_java_package_matrix/large_java_package_matrix_summary.md` |
| Per-workload JSON details | `applications/dependency_packaging_suite/results/large_java_package_matrix/large_java_package_matrix_report.json` |
| Per-workload command logs | `applications/dependency_packaging_suite/results/*/*/logs/` |

## OpenCV Extended Matrix

Runner:

```text
paper_reasoning/applications/dependency_packaging_suite/run_opencv_workload_matrix.py
```

Outputs:

```text
paper_reasoning/applications/dependency_packaging_suite/results/opencv_workload_matrix/
```

The runner reuses the previously validated OpenCV minimal install, creates a
workload-specific pruned package, compiles a C++ workload directly with `g++`,
and validates the OpenCV dependency closure with `readelf`, `ldd`, and
`LD_DEBUG=libs`. The current sandbox blocks ptrace-based `strace`, so
`LD_DEBUG` is the runtime loader evidence source.

| Workload | Validated OpenCV slice | Package size | Result |
|---|---|---:|---|
| `core_matrix` | `core` | 31.126 MB | pass |
| `imgproc_edges` | `core`, `imgproc` | 57.576 MB | pass |
| `imgcodecs_read` | `core`, `imgcodecs`, `imgproc` | 62.159 MB | pass |
| `orb_feature_pipeline` | `core`, `features2d`, `imgcodecs`, `imgproc` | 65.340 MB | pass |

Leave-one-out runner:

```text
paper_reasoning/applications/dependency_packaging_suite/run_opencv_workload_omission_matrix.py
```

All 10 workload-module omissions failed at compile/link, supporting
module-level necessity for the validated workload slices.

## Large Java Package Matrix

Runner:

```text
paper_reasoning/applications/dependency_packaging_suite/run_large_java_package_matrix.py
```

Outputs:

```text
paper_reasoning/applications/dependency_packaging_suite/results/large_java_package_matrix/
```

This runner extracts Java package/import facts from two large local source
trees, computes the package closure for each workload seed, compiles only the
selected source packages through the JDK compiler API, runs a smoke workload,
and then removes each retained package one at a time. Compile-only stubs for
annotation or optional Kotlin reflection APIs are generated and recorded as
metadata; they are not counted as project source.

| Project | Source files | Packages | Package-import edges | External compile-only imports |
|---|---:|---:|---:|---:|
| `guava` | 610 | 18 | 76 | 27 |
| `fastjson2_core` | 468 | 20 | 104 | 6 |

| Project | Workload | Seed packages | Selected packages | Source files | Stubs | Compile | Runtime | Omission necessity |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `guava` | `guava_base_strings` | `com.google.common.base` | 3 | 59 | 26 | pass | pass | 3/3 |
| `guava` | `guava_collect_immutable` | `com.google.common.collect` | 6 | 318 | 26 | pass | pass | 6/6 |
| `guava` | `guava_hashing` | `com.google.common.hash` | 6 | 136 | 26 | pass | pass | 6/6 |
| `fastjson2_core` | `fastjson_parse_object` | `com.alibaba.fastjson2` | 17 | 457 | 5 | pass | pass | 17/17 |
| `fastjson2_core` | `fastjson_filter_serialize` | `com.alibaba.fastjson2`, `com.alibaba.fastjson2.filter` | 17 | 457 | 5 | pass | pass | 17/17 |

Runtime evidence:

```text
OK guava_base_strings a|b|c
OK guava_collect_immutable c
OK guava_hashing a1453f38
OK fastjson_parse_object para
OK fastjson_filter_serialize {"x_name":"para"}
```

## What The Results Validate

The positive compile/link/run checks validate sufficiency: for each workload,
the selected module or package slice contains enough code and binary/runtime
support to execute the target behavior.

The omission checks validate necessity at the retained module/package level:
each retained OpenCV module or Java package is removed once, and the resulting
slice fails. The removed dependencies are therefore required for these
workloads under the tested configuration.

The combined result is stronger than a static dependency-list comparison. It
connects dependency facts to executable artifacts, then uses negative
experiments to check whether retained dependencies matter.

## Summary

```text
Beyond proof-status architecture queries, PARF can drive an engineering
dependency-packaging workflow. On OpenCV, proof-guided slices compile, link,
and run across four workload-specific C++ packages, and all ten retained-module
omission checks fail as expected. On Guava and Fastjson2 core, package/import
facts produce five large Java source-package slices over projects containing
610 and 468 Java files respectively; all five slices compile and execute, and
all forty-nine retained-package omissions fail. Together, these nine workload
validations, fifty-nine omission checks, and seven OpenCV build/link/runtime
stages support the application claim that PARF's typed fact/proof contract can
be connected to build and runtime validators for large dependency-packaging
tasks while keeping global minimality and workload coverage as explicit
validation boundaries.
```

## Experiment Configuration

- Results validate the current local source checkouts, platform, compiler, and
  smoke workloads.
- OpenCV runtime loader evidence uses `LD_DEBUG` because sandbox policy blocks
  ptrace-based `strace`.
- Java experiments validate source-package sufficiency through direct JDK
  compilation and runtime checks, not full Maven lifecycle behavior.
- Java compile-only stubs model annotation and optional reflection APIs; the
  generated stub list is recorded in the per-workload JSON reports.
- Earlier Commons Lang, Commons CLI, and PARF Python runners remain in the
  directory as auxiliary probes, but they are excluded from the main evidence
  because the current paper-facing standard requires large, separable packages.
