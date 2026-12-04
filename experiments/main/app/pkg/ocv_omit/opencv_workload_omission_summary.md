# OpenCV Workload Leave-One-Out Omission Matrix

- Generated at: `2026-06-30T10:44:26.053762+00:00`
- Cases: `10`
- Necessity supported: `10/10`

| Workload | Omitted module | Remaining modules | Compile/link | Runtime | First failed stage | Necessity supported |
|---|---|---|---:|---:|---|---:|
| `core_matrix` | `core` | none | `False` | `False` | `compile_or_link` | `True` |
| `imgproc_edges` | `core` | `imgproc` | `False` | `False` | `compile_or_link` | `True` |
| `imgproc_edges` | `imgproc` | `core` | `False` | `False` | `compile_or_link` | `True` |
| `imgcodecs_read` | `core` | `imgcodecs`, `imgproc` | `False` | `False` | `compile_or_link` | `True` |
| `imgcodecs_read` | `imgcodecs` | `core`, `imgproc` | `False` | `False` | `compile_or_link` | `True` |
| `imgcodecs_read` | `imgproc` | `core`, `imgcodecs` | `False` | `False` | `compile_or_link` | `True` |
| `orb_feature_pipeline` | `core` | `features2d`, `imgcodecs`, `imgproc` | `False` | `False` | `compile_or_link` | `True` |
| `orb_feature_pipeline` | `features2d` | `core`, `imgcodecs`, `imgproc` | `False` | `False` | `compile_or_link` | `True` |
| `orb_feature_pipeline` | `imgcodecs` | `core`, `features2d`, `imgproc` | `False` | `False` | `compile_or_link` | `True` |
| `orb_feature_pipeline` | `imgproc` | `core`, `features2d`, `imgcodecs` | `False` | `False` | `compile_or_link` | `True` |

## Interpretation

Each case removes one retained OpenCV module from the workload-specific package. A compile/link or runtime failure supports module-level necessity for that workload, package configuration, and platform.
