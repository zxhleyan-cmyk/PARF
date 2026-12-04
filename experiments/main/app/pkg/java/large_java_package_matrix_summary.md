# Large Java Package-Slice Compile/Run Matrix

- Generated at: `2026-06-30T11:19:39.320249+00:00`
- Projects: `2`
- Workloads passed: `5/5`

## Project Fact Counts

| Project | Source files | Packages | Package-import edges | External compile-only imports |
|---|---:|---:|---:|---:|
| `guava` | `610` | `18` | `76` | `27` |
| `fastjson2_core` | `468` | `20` | `104` | `6` |

## Result Matrix

| Project | Workload | Seed packages | Selected packages | Source files | Stubs | Compile | Runtime | Omission necessity |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `guava` | `guava_base_strings` | `com.google.common.base` | `3` | `59` | `26` | `True` | `True` | `3/3` |
| `guava` | `guava_collect_immutable` | `com.google.common.collect` | `6` | `318` | `26` | `True` | `True` | `6/6` |
| `guava` | `guava_hashing` | `com.google.common.hash` | `6` | `136` | `26` | `True` | `True` | `6/6` |
| `fastjson2_core` | `fastjson_parse_object` | `com.alibaba.fastjson2` | `17` | `457` | `5` | `True` | `True` | `17/17` |
| `fastjson2_core` | `fastjson_filter_serialize` | `com.alibaba.fastjson2`, `com.alibaba.fastjson2.filter` | `17` | `457` | `5` | `True` | `True` | `17/17` |

## Per-Workload Evidence

### `guava::guava_base_strings`

- Proof interpretation: workload uses Guava base string utilities and their package closure.
- Selected packages: `com.google.common.annotations`, `com.google.common.base`, `com.google.common.base.internal`
- Runtime excerpt: `OK guava_base_strings a|b|c`
- Necessary under omission: `3/3`
- Conservative retained packages: none
- Compile-only stubs used: `26`

### `guava::guava_collect_immutable`

- Proof interpretation: workload uses Guava collection packages and transitive support packages.
- Selected packages: `com.google.common.annotations`, `com.google.common.base`, `com.google.common.base.internal`, `com.google.common.collect`, `com.google.common.math`, `com.google.common.primitives`
- Runtime excerpt: `OK guava_collect_immutable c`
- Necessary under omission: `6/6`
- Conservative retained packages: none
- Compile-only stubs used: `26`

### `guava::guava_hashing`

- Proof interpretation: workload uses Guava hash package and transitive base/primitives support.
- Selected packages: `com.google.common.annotations`, `com.google.common.base`, `com.google.common.base.internal`, `com.google.common.hash`, `com.google.common.math`, `com.google.common.primitives`
- Runtime excerpt: `OK guava_hashing a1453f38`
- Necessary under omission: `6/6`
- Conservative retained packages: none
- Compile-only stubs used: `26`

### `fastjson2_core::fastjson_parse_object`

- Proof interpretation: workload uses Fastjson2 core JSON parse/object APIs.
- Selected packages: `com.alibaba.fastjson2`, `com.alibaba.fastjson2.annotation`, `com.alibaba.fastjson2.codec`, `com.alibaba.fastjson2.filter`, `com.alibaba.fastjson2.function`, `com.alibaba.fastjson2.function.impl`, `com.alibaba.fastjson2.internal`, `com.alibaba.fastjson2.internal.asm`, `com.alibaba.fastjson2.internal.trove.map.hash`, `com.alibaba.fastjson2.introspect`, `com.alibaba.fastjson2.modules`, `com.alibaba.fastjson2.reader`, `com.alibaba.fastjson2.schema`, `com.alibaba.fastjson2.support`, `com.alibaba.fastjson2.support.money`, `com.alibaba.fastjson2.util`, `com.alibaba.fastjson2.writer`
- Runtime excerpt: `OK fastjson_parse_object para`
- Necessary under omission: `17/17`
- Conservative retained packages: none
- Compile-only stubs used: `5`

### `fastjson2_core::fastjson_filter_serialize`

- Proof interpretation: workload uses Fastjson2 serialization plus filter package APIs.
- Selected packages: `com.alibaba.fastjson2`, `com.alibaba.fastjson2.annotation`, `com.alibaba.fastjson2.codec`, `com.alibaba.fastjson2.filter`, `com.alibaba.fastjson2.function`, `com.alibaba.fastjson2.function.impl`, `com.alibaba.fastjson2.internal`, `com.alibaba.fastjson2.internal.asm`, `com.alibaba.fastjson2.internal.trove.map.hash`, `com.alibaba.fastjson2.introspect`, `com.alibaba.fastjson2.modules`, `com.alibaba.fastjson2.reader`, `com.alibaba.fastjson2.schema`, `com.alibaba.fastjson2.support`, `com.alibaba.fastjson2.support.money`, `com.alibaba.fastjson2.util`, `com.alibaba.fastjson2.writer`
- Runtime excerpt: `OK fastjson_filter_serialize {"x_name":"para"}`
- Necessary under omission: `17/17`
- Conservative retained packages: none
- Compile-only stubs used: `5`

## Build Configuration

Generated stubs are compile-only stand-ins for annotation or optional reflection APIs. They are recorded as experiment metadata and are not counted as project source. The experiment validates source-package sufficiency for selected workloads; Maven lifecycle behavior, service resources, and optional runtime plugins remain outside this runner.
