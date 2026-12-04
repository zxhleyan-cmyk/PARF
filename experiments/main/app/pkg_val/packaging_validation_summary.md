# OpenCV Minimal Packaging Validation

- Variant: `para_minimal`
- Generated at: `2026-06-22T12:32:35.317583+00:00`
- OpenCV source: `<artifact-root>/applications/opencv_full_validation/external/opencv`
- Mini project: `<artifact-root>/applications/opencv_miniproj_slice/sample_project`

## Verdict

- Configure OpenCV: `True`
- Build/install OpenCV: `True`
- Configure app: `True`
- Build app: `True`
- Smoke test: `True`
- Binary dependency check: `True`
- Runtime trace check: `True`
- Overall: `True`

## PARF Source-Level Slice

- OpenCV modules: `core`, `features2d`, `imgcodecs`, `imgproc`
- Codec/library expectation: `jpeg`

## Observed Binary Dependencies

- `readelf` OpenCV modules: `core`, `features2d`, `imgcodecs`, `imgproc`
- `ldd` OpenCV modules: `core`, `features2d`, `imgcodecs`, `imgproc`
- Unexpected OpenCV modules: none
- JPEG library observed by ldd: False

## Runtime Trace

- `LD_DEBUG` OpenCV modules: `core`, `features2d`, `imgcodecs`, `imgproc`
- `strace openat` OpenCV modules: `core`, `features2d`, `imgcodecs`, `imgproc`
- Runtime unexpected modules: none

## Smoke Test

- Input image: `<artifact-root>/applications/opencv_packaging_validation/results/para_minimal/testdata/input.jpg`
- Exit code: `0`
- Keypoints: `72`

## Package Size

- Install size: `65.34` MB

## Interpretation

The PARF source-level slice passed configure, build, link, smoke runtime, and binary/runtime dependency checks for this target, OpenCV checkout, and platform.
