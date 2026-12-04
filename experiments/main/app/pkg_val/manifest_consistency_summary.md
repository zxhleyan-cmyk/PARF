# Build/Manifest Consistency Explanation

- Generated at: `2026-06-23T02:59:14.522579+00:00`
- Project: `<artifact-root>/applications/opencv_miniproj_slice/sample_project`
- Runtime OpenCV closure: `core`, `features2d`, `imgcodecs`, `imgproc`

## Dependency Explanation Table

| Dependency | Manifest role | Source evidence | PARF proof | Runtime observed | Consistency |
|---|---|---|---:|---:|---|
| `core` | declared_component | transitive_only | `True` | `True` | manifest_source_proof_runtime |
| `features2d` | declared_component | include+symbol | `True` | `True` | manifest_source_proof_runtime |
| `imgcodecs` | declared_component | include+symbol | `True` | `True` | manifest_source_proof_runtime |
| `imgproc` | declared_component | include+symbol+symbol | `True` | `True` | manifest_source_proof_runtime |
| `libjpeg` | codec_not_opencv_component | workload_format | `True` | `False` | proof_workload_codec |

## Key Observations

- `features2d`, `imgcodecs`, and `imgproc` are aligned across CMake declarations, direct source evidence, PARF proofs, and runtime closure.
- `core` is runtime-observed and PARF-supported through a transitive module dependency, even though include-only and symbol-only heuristics miss it.
- `libjpeg` is supported by workload/format evidence. In this OpenCV build it is provided by built-in `libjpeg-turbo`, so it is validated by JPEG smoke tests rather than by a separate `libjpeg.so` entry in `ldd`.
- This experiment explains build/manifest consistency; it does not replace CMake, `ldd`, or runtime tracing.

## Interpretation

PARF acts as a proof layer over build and source evidence. Build manifests say what the project declares, source facts say what code references, PARF explains why a dependency is supported, and binary/runtime tools validate what the platform actually links or loads.

## Proof Snippets

### `core`
- `moduleDependsOn(imgproc, core)`
- `projectIncludesHeader(edge_orb_demo, opencimpl/imgproc.hpp)`
- `headerBelongsToModule(opencimpl/imgproc.hpp, imgproc)`

### `features2d`
- `projectIncludesHeader(edge_orb_demo, opencimpl/features2d.hpp)`
- `headerBelongsToModule(opencimpl/features2d.hpp, features2d)`

### `imgcodecs`
- `projectIncludesHeader(edge_orb_demo, opencimpl/imgcodecs.hpp)`
- `headerBelongsToModule(opencimpl/imgcodecs.hpp, imgcodecs)`

### `imgproc`
- `projectIncludesHeader(edge_orb_demo, opencimpl/imgproc.hpp)`
- `headerBelongsToModule(opencimpl/imgproc.hpp, imgproc)`

### `libjpeg`
- `projectReadsFormat(edge_orb_demo, jpeg)`
- `formatImplementedBy(jpeg, libjpeg)`
