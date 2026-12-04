# OpenCV Workload Matrix Validation

- Generated at: `2026-06-23T02:28:19.695358+00:00`
- Overall expectation met: `True`
- Valid JPEG cases: `12/12`
- Negative cases behaved as expected: `2/2`

## Cases

| Case | Expected | Exit | Keypoints | Expectation met |
|---|---:|---:|---:|---:|
| `valid_jpeg_01` | `success` | `0` | `72` | `True` |
| `valid_jpeg_02` | `success` | `0` | `0` | `True` |
| `valid_jpeg_03` | `success` | `0` | `467` | `True` |
| `valid_jpeg_04` | `success` | `0` | `462` | `True` |
| `valid_jpeg_05` | `success` | `0` | `459` | `True` |
| `valid_jpeg_06` | `success` | `0` | `0` | `True` |
| `valid_jpeg_07` | `success` | `0` | `469` | `True` |
| `valid_jpeg_08` | `success` | `0` | `0` | `True` |
| `valid_jpeg_09` | `success` | `0` | `0` | `True` |
| `valid_jpeg_10` | `success` | `0` | `463` | `True` |
| `valid_jpeg_11` | `success` | `0` | `0` | `True` |
| `valid_jpeg_12` | `success` | `0` | `0` | `True` |
| `corrupt_jpeg` | `failure` | `1` | `None` | `True` |
| `missing_file` | `failure` | `1` | `None` | `True` |

## Interpretation

The validated PARF package handled all valid JPEG workloads and rejected invalid or missing inputs as expected.
