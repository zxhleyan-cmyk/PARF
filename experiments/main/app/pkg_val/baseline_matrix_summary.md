# Dependency-Slice Baseline Matrix

- Generated at: `2026-06-23T02:28:42.688061+00:00`
- Observed runtime closure: `core`, `features2d`, `imgcodecs`, `imgproc`

## Baselines

| Baseline | Phase | Modules | Missing vs runtime | Extra vs runtime | Matches runtime | Explainability |
|---|---|---|---|---|---:|---|
| `PARF proof-backed slice` | pre-build + validated | `core`, `features2d`, `imgcodecs`, `imgproc` | none | none | `True` | proof trace + verifier + runtime validation |
| `CMake COMPONENTS declaration` | pre-build declaration | `core`, `features2d`, `imgcodecs`, `imgproc` | none | none | `True` | developer declaration only |
| `include-only heuristic` | source heuristic | `features2d`, `imgcodecs`, `imgproc` | `core` | none | `False` | header references only |
| `symbol-only heuristic` | source heuristic | `features2d`, `imgcodecs`, `imgproc` | `core` | none | `False` | symbol references only |
| `ldd runtime closure` | post-build observation | `core`, `features2d`, `imgcodecs`, `imgproc` | none | none | `True` | exact observed closure but no source proof |

## CMake COMPONENTS Probe

Component omission showed that omitting `core`, `imgproc` still produced binaries that loaded those modules, while omitting `features2d`, `imgcodecs` caused link failure.

## Interpretation

PARF and ldd match the observed runtime closure in this workload. The difference is that PARF is available before packaging and carries source-level proof evidence, while ldd is post-build. Include-only and symbol-only heuristics miss transitive core. CMake COMPONENTS matches the final set in the original project but the omission probe shows that declarations alone are not a reliable dependency-closure explanation.
