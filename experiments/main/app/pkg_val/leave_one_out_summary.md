# OpenCV Leave-One-Out Dependency Necessity Validation

- Generated at: `2026-06-23T02:03:25.481384+00:00`
- Base install: `<artifact-root>/applications/opencv_packaging_validation/results/para_minimal/opencv_install`
- Test image: `<artifact-root>/applications/opencv_packaging_validation/results/para_minimal/testdata/input.jpg`

## Verdict

- Overall necessity supported: `True`

| Removed module | Configure | Build | Smoke | First failed stage | Necessity supported |
|---|---:|---:|---:|---|---:|
| `core` | `False` | `False` | `False` | `configure` | `True` |
| `features2d` | `False` | `False` | `False` | `configure` | `True` |
| `imgcodecs` | `False` | `False` | `False` | `configure` | `True` |
| `imgproc` | `False` | `False` | `False` | `configure` | `True` |

## Interpretation

Each retained OpenCV module failed under leave-one-out package pruning, so the experiment supports module-level necessity for this application, build configuration, platform, and workload.

## Variant Logs

### remove `core`

- Removed files: `lib/libopencv_core.so`, `lib/libopencv_core.so.4.14.0`, `lib/libopencv_core.so.414`
- Configure log: `results/leave_one_out/remove_core/logs/app_configure.log`
- Build log: `None`
- Smoke log: `None`

### remove `features2d`

- Removed files: `lib/libopencv_features2d.so`, `lib/libopencv_features2d.so.4.14.0`, `lib/libopencv_features2d.so.414`
- Configure log: `results/leave_one_out/remove_features2d/logs/app_configure.log`
- Build log: `None`
- Smoke log: `None`

### remove `imgcodecs`

- Removed files: `lib/libopencv_imgcodecs.so`, `lib/libopencv_imgcodecs.so.4.14.0`, `lib/libopencv_imgcodecs.so.414`
- Configure log: `results/leave_one_out/remove_imgcodecs/logs/app_configure.log`
- Build log: `None`
- Smoke log: `None`

### remove `imgproc`

- Removed files: `lib/libopencv_imgproc.so`, `lib/libopencv_imgproc.so.4.14.0`, `lib/libopencv_imgproc.so.414`
- Configure log: `results/leave_one_out/remove_imgproc/logs/app_configure.log`
- Build log: `None`
- Smoke log: `None`
