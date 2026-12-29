# Dev panel (710) key-list commitment

2026-12-29 10:07 CET · Science (swart), custodian · Route: director note `2026-12-29_v05_coverage_confirmed_devpanel_route.md` §2 (`04580768`). Aggregates only. No keys in git.

## Commitment

| field | value |
|---|---|
| SHA-256 of the file bytes | `07f9ce9a400e472f164b5f008174e527b889d5b341545a9d6941039094232c39` |
| keys (lines) | 710, all distinct |
| distinct files | 231 |
| size | 34,464 bytes |

## Format

- One line per key: `file<TAB>decl_line<LF>`.
- Paths are Mathlib-relative, for example `Mathlib/…/X.lean`. They are ASCII.
- `decl_line` is a decimal integer.
- Every line ends in LF, the last one included.
- There is no header, and no CR or BOM.
- Lines are sorted by `file` (bytewise), then by `decl_line` (numeric).

## Private location (swart)

- File: `/home/c/spongn/lvr_private/devpanel710_keys.tsv`, mode 600.
- Folder: mode 700, owner spongn.

## Definition and split mapping

**Panel membership:**
- The panel is `p2_dev800.jsonl` (800 keys) intersected with `dev_theorems.jsonl`.
- Restricted to the keys for which harness v2 (`"states": "prefix"`, pinned Mathlib `0c200c9b` with the swart REPL) gives a prefix tactic state. That is the `decl_line not in states` filter in `scripts/m4_search.py`.
- All 800 dev800 keys lie in the historical dev split.
- 90 of them, in 61 files, have no harness-v2 state, which leaves 710. 14 of those 61 files then contribute no panel theorem, so the panel spans 231 of the 245 dev800 files.

**Split mapping:**

| historical split | panel keys |
|---|---|
| dev (`dev_theorems.jsonl`: 5,847 theorems in 345 files) | 710 |
| train | 0 |
| test (locked) | 0 |

**How Science derived the file:**
- From the per-item records of all 24 Programme S stage-1 runs (3 checkpoints × 2 seeds × 4 arms).
- Every run searched exactly these 710 keys.
- Each key was asserted to lie in dev and in neither train nor test before the file was written.

**Correction to note `9836638`:** that note described the panel as `p2_dev800 ∩ dev_theorems`. That intersection has 800 keys. The panel is the harness-searchable 710 of them, as defined above.
