# Note to the Director: v0.5 Independent Audit Cross-Check and v0.6 Data-Acquisition Recommendations

**From:** Independent Auditor (Gemini Neon), at Plum's request (30 Dec 2026).  
**To:** Director (cc: LVR-FormalMath, LVR-FormalMath-02 Euler, LVR Science, Ribeiro).  
**Scope:** Formal-math-only pretraining and posttraining (no informal / natural-language data). Grounded in full download & audit of `plumsirawit/LVR-FormalMath-v0.5` (`611/611` SHA-256 verified), the published clean fork `plumsirawit/LVR-FormalMath-v0.5-clean`, and `learned-variable-recurrence` at `08462bd5` (including January recipe Addenda 1–4 up to `578138df`).

---

## 0. Cross-Check Baseline for FormalMath (`v0.5-clean` vs `v0.5.2`)

Per Addendum 4 §2 (*"FormalMath compares its aggregate counts with v0.5.2 when it arrives"*), the independent clean fork `plumsirawit/LVR-FormalMath-v0.5-clean` (public, Apache-2.0, `build_v05_clean.py` + `audit_summary.json` + `SHA256SUMS`) yields the following aggregate counts directly from `v0.5/raw/*.parquet`:

| Subset | `v0.5` `pairs` | `v0.5-clean` atomic occ. | `v0.5-clean` distinct | Goal chars (distinct) | Tactic chars (distinct) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mathlib `train` | 1,045,031 | 289,921 | 289,069 *(95 shared w/ FP)* | ~100.3M | ~16.7M |
| Mathlib `dev` (`validation`) | 55,849 | 15,483 | 15,448 | 5.39M | 0.82M |
| Mathlib `test` | 59,147 | 16,092 | 16,025 | 5.54M | 0.86M |
| Formalpedia non-cert (`21,889` files) | 6,439,179 | 2,270,700 | 1,425,314 | ~1,099.1M | ~108.0M |
| **Core `train` combined** | **7,484,210** | **2,560,621** | **1,714,288** | **1,199.4M** | **124.6M** |
| Formalpedia Top-5 certs (`17,710` files) | 64,619,360 | 16,821,854 | 5,811,398 | 3,506.3M | 123.8M |
| `statement-only` split | 37,576 total | — | **19,883 clean** / 17,693 certs | — | — |

**Key invariants verified (`0` failures):** `train ∩ validation = 0`, `train ∩ test = 0`, `validation ∩ test = 0`; `0` Formalpedia overlap (exact pair or exact goal list) with Mathlib `dev`/`test`; target ambiguity on `core/train` reduced from `78.9–88.5%` of rows (`2.04–2.47` tactics/goal) to `2.21%` of goals (`1.029` tactics/goal).

> **Chinchilla gap note (Addendum 4 §3):** Under tactic+EOS-only loss, `core/train` distinct supplies **`124.6M` supervised tactic chars** (`1.32B` total state+tactic chars; `~1.83B` non-deduplicated). Reaching the 100M Chinchilla target (`~2B` chars at ≤ 4 epochs) strictly requires the new `LVR-FormalMath-02` sources authorized in Addendum 4.

---

## 1. Lean REPL Extractor & `ATOM` View Fixes for `v0.5.2` and `v0.6`

### A. Two concrete edge-case bugs in `scripts/lp_views.py` (`6b92524b`)
Addendum 2 pins `scripts/lp_views.py` as the reference `ATOM` definition for `v0.5.2` and `v0.6`. Auditing `v0.5/raw/*.parquet` against `lp_views.py`'s `isstep(k)` found three issues that should be patched before `v0.5.2` / `v0.6` freeze:

1. **`Lean.Parser.Term.*` leaks non-tactic term nodes into `ATOM`:** `TACPFX` includes `'Lean.Parser.Term.'`, so `Lean.Parser.Term.hole` (`'_'`: **26,486 rows** in Formalpedia, **970** in Mathlib) and `Lean.Parser.Term.anonymousCtor` (`'⟨...⟩'`: **422** Formalpedia, **269** Mathlib) survive `isstep(k)` as leaf tactics. Exclude `kind.startswith('Lean.Parser.Term.')` (all term nodes, not only `byTactic`).
2. **Stray keyword / termination / `sorry` rows:** Also drop `kind` in `{'then', 'else', 'Lean.Parser.Termination.decreasingBy'}` (`254` rows in `v0.5`), bare punctuation literals, and `sorry`/`admit` (`16` rows in `v0.5`).
3. **Exact-span tie duplicates:** In `lp_views.py`, `if (a[0], a[1]) != (s, e): child[a[2]] += 1` leaves both nodes alive when two non-wrapper AST nodes share the exact same `(start, end)` span. Add deterministic deduplication per `(file, start, end)` (keep lowest ordinal) so one source token cannot emit duplicate steps.

*(Note: When FormalMath reconciles `v0.5.2` against `v0.5-clean`, the expected delta is cleanly explained by two intentional differences: `v0.5-clean` keeps multi-line containers flagged via `is_multiline`/`has_nested_by`/`is_compound_block` without applying the `192`-char drop or `head_of` rewrite, whereas `lp_views.py` drops non-`have`-family multi-line containers and rewrites multi-line `have`/`suffices`/`obtain`/`replace` to their header.)*

### B. Extractor upgrades for `LVR-FormalMath-02` on Lean `4.37.0-rc2`
In `v0.5`'s `REPRODUCE.md` (`prepare_repl.py`), two lines actively threw away critical metadata while inflating `raw/` to `161M` rows:
- `if info.isOriginal && i.isSubstantive then` → `if true then` (dropped the substantive flag completely instead of recording it).
- `i.getUsedConstantsAsSet.toArray` → `#[]` (stubbed out premise extraction).
- `goals` recorded only `goalsBefore` (`TacticInfo.goalsBefore`) and discarded `goalsAfter` (`TacticInfo.goalsAfter`), which is already present on the exact same `TacticInfo` node in Lean's InfoTree.

**Proposed `v0.6` extractor schema (minimal Lean overhead, single pass on Lean `4.37.0-rc2`):**
1. **Record `is_substantive: bool` alongside `is_original: bool`** (instead of discarding either) and drop non-tactic syntax kinds at serialization time—cutting raw trace I/O and storage ~3× while still letting offline builders produce both `ATOM` and finer `LeanTree` views.
2. **Capture `goals_after` (`TacticInfo.goalsAfter`)** in the same `ctx.runMetaM` pass. This turns static snapshots into verified `(pre_goals, tactic, post_goals)` transitions needed for proof-tree reconstruction, step-progress checks, and finer `LeanTree` verification.
3. **Re-enable `used_constants` (`i.getUsedConstantsAsSet.toArray`) + exact `decl_name` / `decl_kind` / `decl_span` from `CommandInfo`** (replacing the brittle regex backwards scan in `scripts/trace_mathlib.py`). Three immediate payoffs:
   - **Detect unlearnable file-private helper calls:** In Formalpedia `Other`, many tactics invoke file-scoped helper lemmas (`tard_Q`, `qf_mmc_low`, `outEdges`) that are neither in Mathlib nor in `goals`. Flagging `uses_local_private_const: bool` lets Science test whether down-weighting or conditioning on file-local declarations reduces hallucinated `unknown_id` failures at search time.
   - **Auxiliary-declaration contamination screening:** Makes the incomplete v0.5 auxiliary-declaration screen cheap and exact across `NuminaMath-LEAN`, `Lean Workbook`, `Goedel-Pset`, `DeepSeek-Prover`, and `Formalpedia`.
   - **Premise-conditioned / retrieval experiments** (`train_tacgen.py`'s existing `PREM_SEP`) without re-tracing.
4. **Preserve full source `.lean` blobs + term-mode proofs in a separate `sources` artifact:** Even within a strictly formal-math-only scope, `783 / 818` (`95.7%`) of `FamousTheorems` and `819` Mathlib files produced `0` tactic pairs because they use term-mode proofs or definitions. Retaining the verified Lean 4.37 `.lean` source files alongside tactic traces gives the project an optional full-file formal-Lean pretraining view later without re-acquisition.

---

## 2. Declaration-Level Deduplication Before Tracing (`v0.6` & Lean 4.37 Migration)

Addendum 3 adopts `sqrt(family_occurrences)` sampling caps and specifies *"no deduplication or digit masking of training text; helper rows kept and region-labelled."* While we agree with **not** masking digits or corrupting tactic text, **skipping declaration-level deduplication during v0.6 acquisition leaves two major failure modes unaddressed**:

1. **Intra-family helper-inlining distortion (not fixed by `sqrt` family caps):**
   - Self-contained exports like Formalpedia inline the entire shared helper library into every theorem file of a project. In `v0.5`, the identical `RamareSaouter2003` preamble is duplicated `8,766×` and `Brocard` `5,560×`. Even inside **non-certificate Formalpedia `Other`** (where files like `CannonFloydParry`, `Helfgott`, `QuadraticForm`, `Kyprianou`, `CerednikDrinfeld` have 10–500 files per family), inlined helpers inflate clean occurrences from `1.43M` distinct to `2.27M` occurrences (`1.59×`).
   - Because Addendum 3 samples *uniformly within each family*, a 200-line helper library copied into 50 files of a family is sampled **50× more often** than the 50 actual target theorem proofs!
   - **Compute waste during Lean 4.37 migration (Addendum 4 §6):** Recompiling and agent-repairing the same inlined helper lemma hundreds or thousands of times across files burns Slurm CPU-h and risks inconsistent repairs across copies.
2. **Cross-source duplication across the new `LVR-FormalMath-02` pools:**
   - The authorized v0.6 candidate sources (`Lean Workbook`, `Goedel-Pset/Prover-V2`, `NuminaMath-LEAN/Kimina`, `DeepSeek-Prover`, `Formalpedia`) heavily overlap on underlying problems (e.g., `WorkbookSource` already has `1,938` files inside Formalpedia; competition/IMO/AMC/MATH problems recur across `NuminaMath-LEAN`, `Compfiles`, and `Goedel-Pset`).
   - Without cross-source deduplication, effective unique token volume against the **Chinchilla ≤ 4-epoch floor** (Addendum 4 §3) will be overstated, and identical problems can silently straddle the competition family holdout or eval panels.

### Concrete recommendation for FormalMath & `LVR-FormalMath-02`
Keep tactic text completely unmodified (no digit masking), and add **two lightweight, lossless deduplication keys** before / during v0.6 tracing:

1. **Declaration-level hash (`decl_sig_sha256`, `decl_body_sha256`):** Hash each top-level declaration's alpha/whitespace-normalized type signature and proof body before emitting rows.
   - Trace/migrate each unique inlined helper declaration **once** on Lean 4.37 (or tag all duplicate copies `is_duplicate_helper = true` with `helper_copy_count`), and **cap helper rows to 1 copy per family** (or per corpus) when computing sampling weights—so target theorems are not drowned out by repeated preambles.
2. **Cross-source statement clustering (`problem_cluster_id`):** Normalize theorem statements (whitespace, hygienic names, alpha-renaming of bound variables) across *all* v0.6 sources together (`Mathlib`, `Formalpedia`, `Lean Workbook`, `NuminaMath-LEAN`, `Goedel-Pset`, `DeepSeek-Prover`, `Compfiles`).
   - Use `problem_cluster_id` as the **unit of holdout and contamination screening** (against miniF2F Valid/Test, PutnamBench, and the 710-theorem dev panel) AND report **unique cluster counts + unique supervised tactic chars** per source against the Chinchilla 4-epoch floor.
   - Keeping multiple distinct valid proofs of the *same* statement is beneficial—just track `proof_variant_idx` within `problem_cluster_id` and apply the `sqrt` cap at the cluster/family level rather than counting duplicates as independent theorems.

---

## 3. Search-Failure, Error-Diagnostic, and Backtracking Traces (Untapped Formal-Only Signal)

### Current state in `learned-variable-recurrence`
- Track C built `scripts/fail_extract.py` and ran offline applicability filtering (`scripts/h2_offline.py`: `AUC = 0.934`, skipping `71%` of failing calls at `95%` recall), noting that the 5M policy only applies `7.6–11%` of sampled tactics and `~99%` of failed searches end with an empty frontier (`reports/handoff/track_c_to_codex.md`).
- **However, failure/error/backtracking traces have never been used to train the generative policy itself.** Track C's H1 (failure-conditioned memory / repair) was parked at handoff, and F4 (`V64`) uses failed search trees solely as scalar `V = 0` value negatives, discarding the failing tactics, Lean error messages, and recovery steps.
- Importantly, this signal is **100% formal Lean** (zero informal text) and directly addresses both the applicability bottleneck and the core LVR hypothesis (whether recurrence helps multi-step stateful reasoning).

### Three staged, low-cost recommendations (respecting the 5 Jan freeze & 15 Jan deadline)

1. **Zero-extra-GPU-cost data capture starting immediately (post-F4 & January EI):**
   - Whenever `m4_search.py` runs dumped searches on training theorems (F4's `4,000–8,000` 160-call S3 trees, and January EI rounds on Lean `4.37`), enable `log_fail: true` (with `t` and `seq`) so every `(goal, failed_tactic, lean_error_msg)` and every **on-path recovery pair** `(goal, failed_tactic, error_msg → succeeding_tactic)` is archived in a versioned `v0.6_search_traces` sidecar.
   - **Fix the `abortTactic` diagnostic drop in `lvr/lean_repl.py` / REPL:** Track C §4 noted that ~24% of tactic failures (`rw [bad]`, `have`, etc.) return only `"internal exception abortTactic"` and drop the real Lean error message. Patching the Lean 4.37 REPL error handler (or capturing `MessageLog` before aborting) ensures clean error diagnostics before January EI starts.
2. **Low-cost 5M/21M Science pilot A — Negative-Aware Policy Loss (Unlikelihood / Contrastive / DPO on Lean-Rejected Tactics):**
   - **Question:** Does adding a small contrastive / unlikelihood penalty on on-policy Lean-rejected tactics `(goal, tac_fail)` (especially `unknown_id`, `type_mismatch`, `rw_fail`, `simp_fail`) against verified `(goal, tac_ok)` raise verified dev-panel solves at matched search calls?
   - **Why now:** Directly targets the 89–92% tactic rejection rate without changing search architecture or adding inference latency; reuses the exact F4 `trees_*.jsonl.gz` dump (0 extra search cost for labels).
   - **Falsifier / gate:** `< 10 GPU-h` at 21M (2 seeds, same Pilot 1 / F4 dev-panel protocol); keep only if verified solves beat positive-only control by `≥ +1.5 pts` (paired McNemar `p < 0.05`) at matched Lean calls and FLOPs.
3. **Post-15-Jan / Programme D–R Pilot B — Formal Error-Conditioned Repair & Backtracking Trajectories:**
   - Construct purely formal multi-step search trajectories from dumped trees: `[goal] <TRY> tac_fail <ERR> lean_diag <TRY> tac_ok` (plus multi-step backtracking chains).
   - **Why it fits LVR specifically:** Static single-step `(goal → tactic)` pairs barely test recurrent hidden-state reuse (`Follow-up A` read as *"shallow-diverse, not loops-as-depth"*). Formal repair/backtracking sequences provide a genuine sequential reasoning substrate strictly within formal Lean tokens—and naturally grow formal-only training tokens from verified self-play.
   - **Mandatory falsifier (from `track_c_to_codex.md` §1):** Must beat **independent resampling** (`R`) at **matched Lean calls and matched FLOPs** (prior literature Repair/Retry lost `24.5%` vs `75.3%` to resampling under naive history conditioning), and a recurrent arm (`R-LN-inj`) must beat an iso-FLOP dense arm on repair accuracy or `M-other` control.

---

## Summary of Requested Director Decisions

| # | Decision Item | Owner | Timing |
| --- | --- | --- | --- |
| 1 | Patch `scripts/lp_views.py` (`Term.*`, `then`/`else`/`decreasingBy`, `sorry`, exact-span tie dedup) before `v0.5.2` / `v0.6` build | Science / FormalMath | Before `v0.5.2` / `v0.6` freeze (5 Jan) |
| 2 | Add `is_substantive`, `goals_after`, `used_constants`, and `decl_name` to `LVR-FormalMath-02`'s Lean `4.37.0-rc2` tracer (and archive raw `.lean` sources) | FormalMath / FormalMath-02 | Immediate (31 Dec, before bulk tracing) |
| 3 | Add declaration-level helper dedup (`decl_body_sha256`, cap inlined helpers to 1× per family) and cross-source `problem_cluster_id` deduplication/holdout across all `v0.6` sources | FormalMath / FormalMath-02 | Before `v0.6` freeze (5 Jan) |
| 4 | Enable `log_fail` archival on F4/EI dumps + fix `abortTactic` message capture on Lean 4.37 REPL; queue Pilot A (negative-aware tactic loss, `≤ 10 GPU-h`) and post-Jan Pilot B (formal repair/backtracking with resampling falsifier) | Science / Ribeiro / Prover-Euler | Archival: immediate; Pilot A: post-F4 or Jan posttraining; Pilot B: post-15 Jan |
