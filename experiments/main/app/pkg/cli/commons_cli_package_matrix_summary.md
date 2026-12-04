# Commons CLI Package-Slice Compile/Run Matrix

- Generated at: `2026-06-30T11:00:11.969594+00:00`
- Source root: `<artifact-root>/finetune_candidate_model/real_projects/sources/commons_cli/src/main/java`
- Available packages: `2`
- Source files: `36`
- Package-import edges: `3`
- Workloads passed: `2/2`

| Workload | Seed packages | Selected packages | Source files | Compile | Runtime | Overall | Omission necessity |
|---|---|---:|---:|---:|---:|---:|---:|
| `default_parser` | `org.apache.commons.cli` | `2` | `36` | `True` | `True` | `True` | `1/1` |
| `option_group` | `org.apache.commons.cli` | `2` | `36` | `True` | `True` | `True` | `1/1` |

## Per-Workload Evidence

### `default_parser`

- Proof interpretation: workload uses core Commons CLI parser classes.
- Selected packages: `org.apache.commons.cli`, `org.apache.commons.cli.help`
- Runtime excerpt: `OK default_parser para`

### `option_group`

- Proof interpretation: workload uses option construction, option groups, and parser package closure.
- Selected packages: `org.apache.commons.cli`, `org.apache.commons.cli.help`
- Runtime excerpt: `OK option_group verbose`
