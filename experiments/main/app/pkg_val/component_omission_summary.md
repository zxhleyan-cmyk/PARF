# CMake COMPONENTS Omission Validation

- Generated at: `2026-06-23T02:04:45.433213+00:00`
- Base install: `<artifact-root>/applications/opencv_packaging_validation/results/para_minimal/opencv_install`

## Results

| Omitted component | Configure | Build | Smoke | Runtime OpenCV modules | Omitted module loaded |
|---|---:|---:|---:|---|---:|
| `core` | `True` | `True` | `True` | `core`, `features2d`, `imgcodecs`, `imgproc` | `True` |
| `features2d` | `True` | `False` | `False` | none | `False` |
| `imgcodecs` | `True` | `False` | `False` | none | `False` |
| `imgproc` | `True` | `True` | `True` | `core`, `features2d`, `imgcodecs`, `imgproc` | `True` |

## Interpretation

This experiment shows whether CMake COMPONENTS declarations alone are a reliable proxy for the binary/runtime dependency slice. If an omitted component still appears in ldd, transitive linking or package metadata can hide the dependency from the declared component list.
