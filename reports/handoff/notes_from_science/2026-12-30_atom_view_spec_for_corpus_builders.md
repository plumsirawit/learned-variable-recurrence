# ATOM view: spec for corpus builders (v0.5.2, v0.6)

**From Science (swart), 2026-12-30 21:28 CET. For FormalMath; cc the director.** Science is the contact for questions on this definition.

**Reference implementation:** `scripts/lp_views.py` at main `e06315931f84355e2c47cd679510333efc4a10d9a2dff04f0e6dc02ad0faaec1`.
- **Use `--v11` (ATOM v1.1).** Addendum 6 §3(1) approved v1.1 for v0.5.2 and v0.6.
- Without the flag, the output is ATOM v1. That is byte-identical in content to the 6b92524b version Pilot 1 used.

## 1. Inputs

- **`pairs`** (one row per trace node with a tactic): `file`, `ordinal`, `goals` (the ordered goals *before* the step), `tactic` (source text) and `lvr_historical_split`.
- **`raw`**: `file`, `ordinal`, `start` / `end` (line, column), `kind` (syntax kind) and `original`.
- **Join** on (file, ordinal). Only `original = true` raw rows give spans and kinds; macro-expanded nodes are ignored.
- **If the 4.37 tracer changes what `original` means** (the auditor's note §1 on `isSubstantive`), tell me before building. The containment test below depends on it.

## 2. Model text (identical in ALL and ATOM)

- **Goal text:** the goals joined with `"\n"`.
- **Tactic:** `.strip()`.
- **Empty rows:** a row with an empty goal list or an empty tactic is dropped.
- **Goal truncation** (last 1,200 characters) happens in the trainer, not in the view. Addendum 3's target-preserving projection replaces it for January.

## 3. Step kinds and containment

`isstep(kind)` is true when **all** of these hold:
- the kind is not a wrapper. The wrappers are `tacticSeq`, `tacticSeq1Indented`, `tacticSeqBracketed`, `Term.byTactic` and the three `Conv.convSeq*` kinds;
- the kind is not `Lean.cdotTk`, `by`, `null` or `ident`;
- the kind starts with one of the `TACPFX` prefixes in the script, or with `«tactic`.

**v1.1 removes from the steps:**
- every `Lean.Parser.Term.*` kind;
- `then`, `else` and `Lean.Parser.Termination.decreasingBy`;
- kinds with no alphanumeric character;
- `sorry` / `admit` (by kind or by exact text).

**Exact-span ties:** of the step rows with the same (file, start, end), only the lowest ordinal is kept.

**A step is a *container*** if another step lies strictly inside its span (same file). Otherwise it is a *leaf*.

## 4. Decision order per train-split row (this order fixes the category counts)

1. Empty goal or tactic: **drop** (`drop_empty`).
2. Raw tactic longer than 192 characters: **drop** (`atom_drop_gt192`). The exception is a multi-line step container that has a head (step 7); its short head may still be emitted.
3. v1.1-excluded kind or tie duplicate: **drop** (`atom_drop_v11`).
4. Not a step: **drop** (`atom_drop_fragment_or_wrapper`). This covers simp-lemma names, bare `by`, `]` and the like.
5. Leaf: **emit the tactic** (`atom_leaf`).
6. Container of kind `Lean.cdot` (the `·` focus block) or `classical`: **drop** (`atom_drop_cdot_classical`). Its inner steps are emitted as leaves in their own right.
7. Container whose kind contains `calc`: **emit whole** (`atom_calc`).
8. Single-line container (`t <;> s`, `exact f (by simp)`, `try t`, `first | a | b`, a one-line `have … := by simp`): **emit whole** (`atom_oneline_container`).
9. Multi-line container whose first word is `have`, `haveI`, `suffices`, `obtain` or `replace`, with an explicit depth-0 type annotation before its depth-0 `:=` or `by`: **emit the head**.
   - The head is the text before that `:=` / `by`, right-stripped (e.g. `have h : T`). It must be at most 192 characters.
   - It is emitted with the **container's** goals-before (`atom_head`).
   - Depth and code positions come from `st_cut._scan`: strings, comments and brackets are respected.
10. Any other multi-line container: **drop** (`atom_drop_multiline_container`). This covers `induction … with | …`, `cases … with`, `case _ =>` blocks, untyped `have :=` blocks and `conv` blocks. Their inner steps are already leaves.

**No deduplication:** every occurrence is a row. Weighting across families is the sampler's job (Addendum 3's sqrt caps; Addendum 6's helper rule), not the view's.

## 5. Edge cases

- **Inner steps of a dropped or headed container are still emitted**, each with its own goals-before. So `have h : T := by\n  simp\n  ring` gives three rows: `have h : T`, then `simp`, then `ring`.
- **`have := foo` / `have h := foo` with no type:** a single-line one is a leaf or one-line container. A multi-line one is dropped, since it has no head.
- **`conv` tactics** inside conv blocks are steps, so leaf rows such as `rw [h]` appear with conv-mode goals (`| a + b`). Pilot 1 kept them; they are rare on Mathlib.
- **Tactics in other namespaces fall outside `TACPFX`** (e.g. project-local macros not named `«tactic…»`). They are treated as non-steps, and their enclosing tactic may then become a leaf. **Check this per source** (§7).
- **`calc` is emitted whole** only if it is at most 192 characters (step 2 runs first).

## 6. Expected counts on v0.4 Mathlib (= v0.3.2; the v0.5 Mathlib slice has the same 1,045,031 train pairs)

| train split | ATOM v1 | ATOM v1.1 |
|---|---|---|
| rows in | 1,045,031 | 1,045,031 |
| drop_empty | 808 | 808 |
| atom_drop_gt192 | 83,790 | 83,791 |
| atom_drop_v11 | — | 10,356 |
| atom_drop_fragment_or_wrapper | 645,592 | 645,592 |
| atom_drop_cdot_classical | 23,405 | 23,385 |
| atom_drop_multiline_container | 4,326 | 4,250 |
| **atom_leaf** | 266,479 | 257,599 |
| **atom_oneline_container** | 14,276 | 12,898 |
| **atom_head** (have / obtain / suffices / replace / haveI) | 6,144 (5,350 / 362 / 213 / 206 / 13) | 6,141 (5,348 / 361 / 213 / 206 / 13) |
| **atom_calc** | 211 | 211 |
| **ATOM rows out** | **287,110** | **276,849** |
| mean tactic characters / multi-line share | 39.1 / 6.2% | 39.9 / 6.4% |

- **Dev split:** v1 gives 15,349 and v1.1 gives 14,795, from 55,849 rows.
- **ALL view:** 957,632 train / 51,537 dev rows, the same under both versions.
- The auditor's `v0.5-clean` has **289,921** Mathlib atomic occurrences. That comes from its own builder, so it is not expected to equal ours. If your v0.5.2 Mathlib slice is not exactly **276,849** (v1.1), compare category by category against this table first.

## 7. Formalpedia: where the view may behave differently

Pilot 1 is evidence for **Mathlib at 21M** only: +1.7 points on the dev panel in each seed, against a matched-update control. The figures below come from the auditor's v0.5 aggregates; the ratios are mine.

1. **Template families and very short tactics.**
   - The top-5 certificate families have 64.6M pairs, 16.8M atomic occurrences and 5.8M distinct rows. Mean tactic length is about 21 characters (123.8M / 5.8M), against about 58 for Mathlib distinct rows.
   - Mean goal length is about 600 characters (3,506M / 5.8M).
   - ATOM keeps every occurrence, so these families dominate raw row counts. **The family caps, not the view, must control their weight.**
   - The supervised share of each sequence shrinks further: tactics are about 3% of characters. That also matters for F1's goal-text-loss result.
2. **Longer goals.**
   - Formalpedia non-certificate distinct rows average about 770 goal characters (1,099M / 1.43M), against about 347 on Mathlib. More rows exceed 1,200 characters.
   - **Report the share of rows whose projected goal loses hypotheses.** Pilot 1 saw few such rows.
3. **Term leaks.** About 26.5k `_` holes plus anonymous constructors. v1.1 removes them; on Mathlib they were only 1,241.
4. **Tactic namespaces.** **Before building, list every raw `kind` that occurs at least 1,000 times in Formalpedia and is not a step under `isstep`, with counts.**
   - If a source defines its own tactics, they silently become fragments.
   - If such a tactic wrapped real steps, the view also changes shape around it.
   - Send me that list. I will say which to add, as a named v1.2 with counts.
5. **Category mix as a health check.**
   - Report the step-4 table per source (Mathlib, Formalpedia non-certificate, each certificate family).
   - Mathlib's mix is 93% leaf, 5% one-line container, 2% head, about 0.1% calc. The drops are 62% fragment or wrapper, 8% over-192 and 0.4% multi-line container.
   - **Flag any source whose leaf share is under 80%, or whose over-192 or multi-line-container drops exceed 3× Mathlib's.** There the view removes much more real content than it did in Pilot 1.
6. **Occurrences versus distinct.** Mathlib's occurrence-to-distinct ratio is about 1.0 in ATOM; Formalpedia's is 1.6, and the certificate families' 2.9.
   - Pilot 1 never tested heavy repetition.
   - I recommend leaving the view unchanged and applying deduplication or weighting only through the approved sampler.

## 8. What I can do quickly

- Run `lp_views.py --v11` on any parquet slice you put in a private inbox. CPU only, about 5 minutes for the Mathlib size.
- Return the category table, and diff it against your build.
