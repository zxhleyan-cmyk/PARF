# OpenCV Workload-Specific Dependency Packaging Matrix

- Generated at: `2026-06-30T10:43:11.537117+00:00`
- Base install: `<artifact-root>/paper_reasoning/applications/opencv_packaging_validation/results/para_minimal/opencv_install`
- Test image: `<artifact-root>/paper_reasoning/applications/opencv_packaging_validation/results/para_minimal/testdata/input.jpg`
- Workloads: `4`
- Overall passed workloads: `4/4`

## Result Matrix

| Workload | Expected slice | Binary closure | Runtime closure | Size MB | Compile/link | Runtime | Binary deps | Runtime trace | Overall |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `core_matrix` | `core` | `core` | `core` | `31.126` | `True` | `True` | `True` | `True` | `True` |
| `imgproc_edges` | `core`, `imgproc` | `core`, `imgproc` | `core`, `imgproc` | `57.576` | `True` | `True` | `True` | `True` | `True` |
| `imgcodecs_read` | `core`, `imgcodecs`, `imgproc` | `core`, `imgcodecs`, `imgproc` | `core`, `imgcodecs`, `imgproc` | `62.159` | `True` | `True` | `True` | `True` | `True` |
| `orb_feature_pipeline` | `core`, `features2d`, `imgcodecs`, `imgproc` | `core`, `features2d`, `imgcodecs`, `imgproc` | `core`, `features2d`, `imgcodecs`, `imgproc` | `65.34` | `True` | `True` | `True` | `True` | `True` |

## Proof-Slice Interpretation

### `core_matrix`

- Proof-backed slice: `core`
- Evidence interpretation: task uses only cv::Mat/core matrix operations; proof slice is core.
- Removed OpenCV libraries: `9` files
- Runtime excerpt: `OK trace=4`

### `imgproc_edges`

- Proof-backed slice: `core`, `imgproc`
- Evidence interpretation: task uses core matrices plus imgproc Canny/rectangle operations.
- Removed OpenCV libraries: `6` files
- Runtime excerpt: `OK edges=192`

### `imgcodecs_read`

- Proof-backed slice: `core`, `imgcodecs`, `imgproc`
- Evidence interpretation: task reads JPEG image data; source-level evidence selects imgcodecs/core, and binary dependency calibration retains imgproc.
- Removed OpenCV libraries: `3` files
- Runtime excerpt: `OK rows=269 cols=400`

### `orb_feature_pipeline`

- Proof-backed slice: `core`, `features2d`, `imgcodecs`, `imgproc`
- Evidence interpretation: task coordinates imgcodecs, imgproc, features2d, and transitive core support.
- Removed OpenCV libraries: `0` files
- Runtime excerpt: `OK keypoints=72`

## Evaluation Scope

The reduced packages pass the listed workloads using the recorded OpenCV build, platform, and inputs. Other workloads and optional codecs/plugins were not tested; these results establish sufficiency for the listed workloads.
