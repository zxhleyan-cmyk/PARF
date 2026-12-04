# Static Extractor Boundary Diagnostic

- Generated at: `2026-06-23T02:40:20.978059+00:00`
- Overall pass: `True`
- Supported sanity cases: `3/3`
- Boundary inconclusive cases: `5/5`

## Results

| Case | Expected | Status | Pass |
|---|---|---|---:|
| `static_import_supported` | `SUPPORTED` | `SUPPORTED` | `True` |
| `static_include_supported` | `SUPPORTED` | `SUPPORTED` | `True` |
| `format_workload_supported` | `SUPPORTED` | `SUPPORTED` | `True` |
| `dynamic_import_boundary` | `INCONCLUSIVE` | `INCONCLUSIVE` | `True` |
| `reflection_boundary` | `INCONCLUSIVE` | `INCONCLUSIVE` | `True` |
| `generated_file_boundary` | `INCONCLUSIVE` | `INCONCLUSIVE` | `True` |
| `optional_feature_boundary` | `INCONCLUSIVE` | `INCONCLUSIVE` | `True` |
| `plugin_registry_boundary` | `INCONCLUSIVE` | `INCONCLUSIVE` | `True` |

## Interpretation

Static evidence paths support ordinary import/include/format cases. Dynamic import, reflection, generated-file, optional-feature, and plugin-registry cases remain `INCONCLUSIVE` because no complete typed fact path connects the project to the dependency. This is the intended conservative boundary: missing static evidence creates a review or validation obligation rather than a deletion claim.

## Proof Examples

### `static_import_supported`

- `fileBelongsToProject(src/table.ts, web_client)`
- `importsModule(src/table.ts, lodash)`
- `moduleProvidedBy(lodash, lodash)`
- `declaresDependency(web_client, lodash)`

### `static_include_supported`

- `fileBelongsToProject(src/reader.cpp, image_tool)`
- `includesHeader(src/reader.cpp, jpeglib.h)`
- `headerProvidedBy(jpeglib.h, libjpeg)`
- `declaresDependency(image_tool, libjpeg)`

### `format_workload_supported`

- `projectReadsFormat(opencv_pipeline, jpeg)`
- `formatImplementedBy(jpeg, libjpeg)`
- `declaresDependency(opencv_pipeline, libjpeg)`
