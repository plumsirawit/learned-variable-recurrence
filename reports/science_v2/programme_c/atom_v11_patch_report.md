# ATOM v1.1 patch to `scripts/lp_views.py`: removed-row counts

**Science (swart), 2026-12-30 21:26 CET.** Director Addendum 6 §3(1) approved the auditor's ATOM patches as a named revision, ATOM v1.1. FormalMath applies them in the v0.5.2 and v0.6 ATOM builds. Pilot 1's result stays attributed to ATOM v1 as run.

## What changed (opt-in `--v11`; without it the output is ATOM v1)

1. Every `Lean.Parser.Term.*` kind stops being a step. It gives no ATOM row, and it no longer makes its enclosing tactic a container.
2. These kinds stop being steps:
   - `then`, `else` and `Lean.Parser.Termination.decreasingBy`;
   - bare punctuation kinds (no alphanumeric character);
   - `sorry` / `admit` (by kind, or tactic text exactly `sorry` / `admit`).
3. **Exact-span ties:** of several step rows with the same (file, start, end), only the lowest ordinal is kept.

## Checks

The data is the local historical Mathlib trace (LVR-FormalMath v0.4, byte-identical to v0.3.2), the same input Pilot 1 used.

- **Without `--v11`, the rebuilt views match Pilot 1's.** The decompressed content of all four files (train/dev × ALL/ATOM) has the same SHA-256 as Pilot 1's. The `.gz` file hashes differ only because gzip stores a timestamp in its header, so compare decompressed content.
- **With `--v11`, ALL is unchanged.** Only ATOM changes.

## Counts (aggregates only)

| split | ATOM v1 rows | ATOM v1.1 rows | net change | rows excluded by the v1.1 rules |
|---|---|---|---|---|
| train | 287,110 | 276,849 | -10,261 (-3.6%) | 10,356 |
| dev | 15,349 | 14,795 | -554 (-3.6%) | 555 |

The net change is slightly smaller than the exclusions. Tactics that had a `Term.*` node as their only inner step become leaves under v1.1, which adds a few rows back.

### By reason

| reason | train | dev |
|---|---|---|
| tie_dup | 9,099 | 503 |
| term_kind | 1,241 | 52 |
| keyword_termination_sorry | 16 | 0 |
| bare_punctuation | 0 | 0 |

### By kind (train; every kind with at least 20 rows, plus all term and keyword kinds)

| reason | kind | train | dev |
|---|---|---|---|
| tie_dup | `Lean.Parser.Tactic.simp` | 3,106 | 200 |
| term_kind | `Lean.Parser.Term.hole` | 893 | 47 |
| tie_dup | `Lean.Parser.Tactic.tacticRfl` | 705 | 30 |
| tie_dup | `Lean.Parser.Tactic.exact` | 544 | 12 |
| tie_dup | `Lean.Parser.Tactic.simpAll` | 422 | 18 |
| tie_dup | `Lean.Parser.Tactic.rwSeq` | 400 | 12 |
| tie_dup | `Lean.Parser.Tactic.cases` | 333 | 25 |
| tie_dup | `Lean.Parser.Tactic.intros` | 329 | 3 |
| tie_dup | `Lean.Parser.Tactic.intro` | 271 | 13 |
| tie_dup | `Lean.Parser.Tactic.assumption` | 265 | 4 |
| term_kind | `Lean.Parser.Term.anonymousCtor` | 256 | 4 |
| tie_dup | `Lean.Parser.Tactic.grind` | 236 | 9 |
| tie_dup | `Lean.Parser.Tactic.apply` | 233 | 6 |
| tie_dup | `Lean.Parser.Tactic.induction` | 204 | 7 |
| tie_dup | `Lean.Parser.Tactic.first` | 191 | 21 |
| tie_dup | `Lean.Parser.Tactic.tacticTry_` | 130 | 15 |
| tie_dup | `Lean.Parser.Tactic.simpa` | 129 | 9 |
| tie_dup | `Aesop.Frontend.Parser.aesopTactic` | 127 | 5 |
| tie_dup | `Mathlib.Meta.FunProp.funPropTacStx` | 124 | 0 |
| tie_dup | `Lean.Elab.Tactic.Ext.ext` | 116 | 1 |
| tie_dup | `Lean.Parser.Tactic.rcases` | 81 | 25 |
| tie_dup | `Lean.Parser.Tactic.rintro` | 80 | 2 |
| term_kind | `Lean.Parser.Term.typeAscription` | 80 | 1 |
| tie_dup | `Lean.Parser.Tactic.refine` | 77 | 3 |
| tie_dup | `Lean.Parser.Tactic.dsimp` | 73 | 13 |
| tie_dup | `«tacticBy_cases_:_»` | 62 | 3 |
| tie_dup | `Lean.Parser.Tactic.constructor` | 61 | 4 |
| tie_dup | `Lean.Parser.Tactic.obtain` | 56 | 2 |
| tie_dup | `Lean.Parser.Tactic.tacticInfer_instance` | 55 | 1 |
| tie_dup | `Lean.Parser.Tactic.paren` | 49 | 9 |
| tie_dup | `Mathlib.Tactic.Tauto.tauto` | 44 | 17 |
| tie_dup | `Mathlib.Tactic.tacticSimp_rw___` | 41 | 5 |
| tie_dup | `Lean.Parser.Tactic.tacticNorm_cast__` | 35 | 0 |
| tie_dup | `Mathlib.Tactic.Positivity.positivity` | 34 | 3 |
| tie_dup | `Lean.Parser.Tactic.«tactic_<;>_»` | 33 | 0 |
| tie_dup | `Mathlib.Tactic.linarith` | 26 | 0 |
| tie_dup | `Mathlib.Tactic.Order.tacticOrder_` | 20 | 0 |
| keyword_termination_sorry | `Lean.Parser.Termination.decreasingBy` | 16 | 0 |
| term_kind | `Lean.Parser.Term.whereFinally` | 10 | 0 |
| term_kind | `Lean.Parser.Term.tuple` | 2 | 0 |
| tie_dup | (other kinds, under 20 rows each) | 407 | |

### ATOM categories, v1 → v1.1 (train)

| category | v1 | v1.1 |
|---|---|---|
| atom_leaf | 266,479 | 257,599 |
| atom_oneline_container | 14,276 | 12,898 |
| atom_head | 6,144 | 6,141 |
| atom_calc | 211 | 211 |
| atom_drop_multiline_container | 4,326 | 4,250 |
| atom_drop_cdot_classical | 23,405 | 23,385 |
| atom_drop_gt192 | 83,790 | 83,791 |

## Reading

- **Exact-span tie duplicates are the main effect:** about 3.2% of Mathlib ATOM rows. They are mostly `simp`, `rfl`, `exact`, `simp_all`, `rw` and `cases`. In ATOM v1, and so in Pilot 1's ATOM-4p fits, each such step appeared twice in the view. That is a small reweighting, not new content.
- **`Term.*` leaks are small on Mathlib** (1,241 train rows, mostly `_` holes and `⟨…⟩`). The auditor found them far larger on Formalpedia (about 26.5k holes), which is where the patch matters most.
- **We do not expect the patch to change Pilot 1's conclusion, but it was not retested.** ATOM v1 and ALL differ mainly in dropping about 646k fragment and wrapper rows; v1.1 moves 3.6% of ATOM rows on top of that.
- **For FormalMath:** run `scripts/lp_views.py OUTDIR --v11` at the commit of this report, or port the three rules. Report the same per-kind table for v0.5.2 / v0.6, and reconcile it against `v0.5-clean`.

