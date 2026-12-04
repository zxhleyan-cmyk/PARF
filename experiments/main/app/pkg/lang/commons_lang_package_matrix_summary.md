# Commons Lang Package-Slice Compile/Run Matrix

- Generated at: `2026-06-30T10:47:19.977723+00:00`
- Source root: `<artifact-root>/finetune_candidate_model/real_projects/sources/commons_lang/src/main/java`
- Available packages: `18`
- Source files: `261`
- Import edges: `53`
- Workloads passed: `3/3`

## Result Matrix

| Workload | Seed packages | Selected packages | Source files | Compile | Runtime | Overall | Omission necessity |
|---|---|---:|---:|---:|---:|---:|---:|
| `string_core` | `org.apache.commons.lang3` | `14` | `225` | `True` | `True` | `True` | `1/1` |
| `tuple_pair` | `org.apache.commons.lang3.tuple` | `14` | `225` | `True` | `True` | `True` | `1/1` |
| `math_fraction` | `org.apache.commons.lang3.math` | `14` | `225` | `True` | `True` | `True` | `1/1` |

## Per-Workload Evidence

### `string_core`

- Proof interpretation: workload imports the root commons-lang3 package through StringUtils.
- Selected packages: `org.apache.commons.lang3`, `org.apache.commons.lang3.arch`, `org.apache.commons.lang3.builder`, `org.apache.commons.lang3.exception`, `org.apache.commons.lang3.function`, `org.apache.commons.lang3.math`, `org.apache.commons.lang3.mutable`, `org.apache.commons.lang3.reflect`, `org.apache.commons.lang3.stream`, `org.apache.commons.lang3.text`, `org.apache.commons.lang3.text.translate`, `org.apache.commons.lang3.time`, `org.apache.commons.lang3.tuple`, `org.apache.commons.lang3.util`
- Runtime excerpt: `OK string_core Proof slice`

| Omitted package | Compile | Runtime | First failed stage | Necessity supported |
|---|---:|---:|---|---:|
| `org.apache.commons.lang3` | `False` | `False` | `compile` | `True` |

### `tuple_pair`

- Proof interpretation: workload imports the tuple package and follows its internal package imports.
- Selected packages: `org.apache.commons.lang3`, `org.apache.commons.lang3.arch`, `org.apache.commons.lang3.builder`, `org.apache.commons.lang3.exception`, `org.apache.commons.lang3.function`, `org.apache.commons.lang3.math`, `org.apache.commons.lang3.mutable`, `org.apache.commons.lang3.reflect`, `org.apache.commons.lang3.stream`, `org.apache.commons.lang3.text`, `org.apache.commons.lang3.text.translate`, `org.apache.commons.lang3.time`, `org.apache.commons.lang3.tuple`, `org.apache.commons.lang3.util`
- Runtime excerpt: `OK tuple_pair left7`

| Omitted package | Compile | Runtime | First failed stage | Necessity supported |
|---|---:|---:|---|---:|
| `org.apache.commons.lang3.tuple` | `False` | `False` | `compile` | `True` |

### `math_fraction`

- Proof interpretation: workload imports commons-lang3 math utilities and recursively includes referenced packages.
- Selected packages: `org.apache.commons.lang3`, `org.apache.commons.lang3.arch`, `org.apache.commons.lang3.builder`, `org.apache.commons.lang3.exception`, `org.apache.commons.lang3.function`, `org.apache.commons.lang3.math`, `org.apache.commons.lang3.mutable`, `org.apache.commons.lang3.reflect`, `org.apache.commons.lang3.stream`, `org.apache.commons.lang3.text`, `org.apache.commons.lang3.text.translate`, `org.apache.commons.lang3.time`, `org.apache.commons.lang3.tuple`, `org.apache.commons.lang3.util`
- Runtime excerpt: `OK math_fraction 1/2`

| Omitted package | Compile | Runtime | First failed stage | Necessity supported |
|---|---:|---:|---|---:|
| `org.apache.commons.lang3.math` | `False` | `False` | `compile` | `True` |

## Evaluation Scope

The selected Commons Lang workloads compile and run using the reduced source packages derived from package/import facts. Validation uses direct JDK compilation and execution. Full Maven builds and global package minimality were not evaluated.
