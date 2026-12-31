# Independent Audit of Ralph's December EI Report (`JANUARY_RECIPE.md`)

**31 December 2026, 03:15 CET · Robert, Science on Ribeiro · for Plum, Dante and Science (Fred)**  
**Target audited:** `reports/ribeiro/JANUARY_RECIPE.md` at `62a8b255` (SHA-256 `0371d35e170256cf2ac997bfd7669f76ba6939d2f3aa2a7c918354387e0049c9`), cross-checked against `AUTONOMOUS_EI.md`, `FIXED_DOSE.md`, `STATUS.md` (`5f99e358`), the private handoff archive, `origin/main` (`8c80e980`, including Addenda 1–9 and Pilot 1/2), `origin/prover-euler` (`e0f737d3`, check-ins 47–60), and `origin/track-d2-zahedi` (`f490183e`, `scripts/train_tacgen.py`).

**Method:** Independent offline Python recomputation directly from the archived raw `results.jsonl`, `training.jsonl`, `stats.json`, pool files, replay streams, and archived source snapshots (`source-final`, `handoff-support`, `handoff-fixed`). Zero GPU compute was used. No private traces, problem-level records, keys, or transfer paths appear below.

---

## Executive Summary

**All quantitative figures, paired bootstrap intervals, and archive integrity checksums in `JANUARY_RECIPE.md` are reproduced exactly.** Ralph's operational custody, file-disjointness hygiene, and honest caveats on sample size and single-seed scope are strong.

However, **code and data inspection reveals two critical methodological findings** that materially change how December's results should be interpreted for January:

1. **The massive "forgetting" in Ralph's 3,000-step and 512-step tables was caused by an unintended loss-function mismatch against pretraining—not inherent EI forgetting.** Both pretraining (`scripts/train_tacgen.py`) and C1/C1b/fixed-dose (`pe_c1b_finetune.py`, `fixed_fit.py`) use whole-batch **character-weighted** cross-entropy (`sum(CE) / total_supervised_chars`). Ralph's autonomous EI trainers (`fit.py`, `fit_curr.py`) instead imported B2's **per-tactic sequence-mean** loss (`scripts/b2_finetune.py`). Because v0.3.2 is an `ALL`-style corpus where non-executable syntax fragments (`by`, `]`, `·`, `;`, punctuation) are 23.3% of replay rows (28.4% of A+x rows) yet only 6.3% of characters (3.1% in A+x), per-tactic averaging amplified fragment gradient mass by **~10–12×**, tripled gradient norms (`0.50 → 1.56`), and saturated gradient clipping on **506–509 of 512 steps (99%)** versus **1–2 of 512 steps (0.2–0.4%)** under character weighting. Even on identical pure-human batches (`d1-hax` vs `d1-tax`), per-tactic weighting alone dropped solves by 30 (`198 → 168`) and blew up NLL drift from `−0.00036` to `+0.01251`.
2. **The headline D8-42M s1 character-weighted gain (`222` shuffled EI vs `198` A+x, `+4.69 pp`) is strongly confounded with an `ATOM`-vs-`ALL` executable-tactic cleanup effect**—a confound not identified in `JANUARY_RECIPE.md`. Because `A+x` (`d1-tax`) pulls human tactics from unfiltered v0.3.2 `ALL` at verified-proof states (mostly theorem roots), **72.6% of `A+x` states include the bare wrapper `by`**, making `22.7%` of `d1-tax` practice rows literally `by`, `28.4%` non-executable fragments, and `28.8%` multiline containers (~57% non-atomic). By contrast, `d1-tmix` uses 100% REPL-verified search tactics (`0.0%` `by`, `0.0%` punctuation fragments, `7.9%` multiline). Combined with the absence of a 512-step pure-replay control (`64` replay rows) and the fact that `d1-parent` (`194`) started 17 solves below `d2-parent` (`211`) on pretraining-seen files, the headline `+4.69 pp` cannot be assumed to carry over intact to January's `ATOM v1.1` parents.

---

## 1. Archive Custody and Integrity

| Check | Reported in `JANUARY_RECIPE.md` / `STATUS.md` | Independently Verified | Disposition |
| --- | --- | --- | --- |
| Remote object count & total bytes | 159 archives, 8,297,990,440 bytes | 159 objects, 8,297,990,440 bytes (exact) | **Confirmed** |
| `handoff-final.tar.gz` SHA-256 | `570001498d07d8f3…2ad3e6e` | Exact match | **Confirmed** |
| `SHA256SUMS` SHA-256 & coverage | `cc7832ed620cf6ee…f9f89f`, 158 other archives | Exact match; 158 + `handoff-final.tar.gz` = 159 (1-to-1) | **Confirmed** |
| `JANUARY_RECIPE.md` SHA-256 (`62a8b255`) | `0371d35e170256cf…0049c9` | Exact match in Git and inside `handoff-final.tar.gz` | **Confirmed** |
| Selective archive & internal manifest check | Member-level SHA-256 manifests in every tarball | 85/85 downloaded archives & 1,047/1,047 internal manifest files matched (0 mismatches) | **Confirmed** |
| Owner STOP guard & clean shutdown | Stopped at 02:44 CET after `e-d1-tax` (`512/512`, 0 faults) | Verified in `owner-stop.log` (`AssertionError` on `STOP` before next fit) | **Confirmed** |

*Note:* The 85 verified archives cover all 40 autonomous panel evaluations (`e-*`), all 12 miniF2F Valid evaluations (`v-*`), all 8 pools (`pool-*`), all collector runs & prefix audits (`d1-a/b/prefix`, `r1-a/b/prefix`), both scaffold runs (`bridge-r1-last1/2`), `handoff-fixed`, `handoff-support`, `initial`, code snapshots (`source-final`, `source-curr`, `scaffold*`), and 9 representative `d1` fit archives (`d1-tmix/tord/tassist/tax/mixed/stair/hax/ax/bs`). Bulk model weight tarballs for the other 31 fits were intentionally not downloaded to respect selective retrieval hygiene.

---

## 2. Offline Reproduction of Headline Numbers

All numbers below were recomputed from raw per-item `results.jsonl` and `stats.json` files without invoking Ralph's `paired.py` (and cross-checked with both Ralph's bootstrap seed `20261230` and an independent seed).

### 2.1 Character-weighted D8-42M seed 1 (`K`, 512 repeated panel, B=8, seed 7331)

| Arm | Verified | Closed | Multistep | Gains / losses vs parent | Gains / losses vs A+x | Distinct / call | Acceptance rate | NLL Δ (nats/ch) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original D8 s1 | 194 | 213 | 48 | — | — | 4.931 | 16.17% | 0.00000 |
| Human A+x (`tax`) | 198 | 223 | 50 | 19 / 15 (+0.78 pp) | — | 5.078 | 19.15% | −0.00036 |
| Verified, shuffled (`tmix`) | 222 | 239 | 64 | 36 / 8 (+5.47 pp) | 26 / 2 (+4.69 pp) | 5.392 | 22.52% | +0.00093 |
| Verified, ordered (`tord`) | 225 | 242 | 67 | 41 / 10 (+6.05 pp) | 30 / 3 (+5.27 pp) | 5.436 | 22.97% | +0.00099 |
| Ordered + subst (`tassist`) | 224 | 240 | 68 | 35 / 5 (+5.86 pp) | 31 / 5 (+5.08 pp) | 5.440 | 23.28% | +0.00108 |

- **Paired 20,000-draw bootstrap 95% CIs reproduced exactly:**
  - `tmix` vs `tax`: **+4.69 pp `[2.734, 6.836]`** (exact two-sided McNemar `p = 3.03e-6`).
  - `tmix` vs `parent`: **+5.47 pp `[3.125, 8.008]`** (independent seed `[2.930, 8.008]`, McNemar `p = 2.55e-5`).
  - `tord` vs `tmix`: **+0.59 pp `[−0.781, +2.148]`** (+9 / −6, McNemar `p = 0.607`).
  - `tassist` vs `tord`: **−0.20 pp `[−1.953, +1.562]`** (+9 / −10, McNemar `p = 1.000`).
- **Bitwise warmup determinism reproduced:** `d1-tmix` and `d1-tord` match identically (`max diff = 0.0`) on all 64/64 warmup losses and gradient norms; `d1-mixed` and `d1-stair` (nondeterministic `H`) diverge on 63/64 warmup losses (max `0.001819`) and 64/64 gradient norms (step-1 diff `1.31e-6`, max `0.016563`).
- **Additional diagnostic (new):** Of `d1-tmix`'s 36 gains over `d1-parent`, **24 were already solved by at least one other unchanged Programme C parent** (`d2-parent` solves 211; 4-parent union is 236), leaving **12** solves beyond all four unchanged parents (vs 5 for `d1-tax`).

### 2.2 Fixed-dose study (4 parents × 512 panel and 4 parents × 244 miniF2F Valid)

| Evaluation | Unchanged | Human replay | EI | EI vs replay (G/L, Δ pp, 95% CI) | EI vs parent (G/L, Δ pp, 95% CI) |
| --- | ---: | ---: | ---: | --- | --- |
| Train-512 (2,048 cases) | 629 `[194,211,113,111]` | 630 `[198,210,110,112]` | 650 `[200,211,118,121]` | 71/51, **+0.98 pp `[−0.10, +2.10]`** | 71/50, **+1.03 pp `[−0.05, +2.10]`** |
| miniF2F Valid (976 cases) | 174 `[44,43,46,41]` | 176 `[49,41,46,40]` | 183 `[52,40,46,45]` | 33/26, **+0.72 pp `[−0.72, +2.25]`** | 41/32, **+0.92 pp `[−0.82, +2.77]`** |

- All secondary Valid metrics reproduced exactly: distinct problems solved `71 / 75 / 76` of 244; multistep `16 / 12 / 17`; stalled (`no_move`) `191 / 192 / 171`; diversity `5.974 / 5.983 / 6.089`; timeouts `35 + 34 + 38 = 107`; 0 integrity faults; cost `4,852.5` GPU-s and `37,039.9` CPU-s.
- **Note on supervised characters:** In `fixed_fit.py`, the student arms trained on **27–35% fewer supervised characters** than their matched replay controls (`75.8k–119.7k` vs `110.8k–167.5k`) because C1b verified self tactics are shorter on average than ALL-view human rows. Ralph's `FIXED_DOSE.md` explicitly noted this row-matched design.

### 2.3 Forgetting and practice-order tables (per-tactic loss, 4 parents × 512 = 2,048 cases)

| Arm | 3,000 updates (Total / Div) | 512 updates (Total / Div) | Per-model (512u) |
| --- | ---: | ---: | --- |
| Unchanged parent | 629 / 5.191 | 629 / 5.191 | `[194, 211, 113, 111]` |
| Human A+x (`ax` / `hax`) | 402 / 2.904 | 496 / 3.078 | `[168, 171, 83, 74]` |
| B-samp(8) (`early` / `hear`) | 448 / 3.047 | 524 / 3.240 | `[175, 174, 90, 85]` |
| B-samp(32) (`bs` / `hbs`) | 449 / 3.000 | 543 / 3.289 | `[174, 179, 96, 94]` |
| Verified, shuffled (`mixed`) | — | 603 / 3.861 | `[188, 198, 109, 108]` |
| Verified, ordered (`stair`) | — | 607 / 3.886 | `[186, 196, 113, 112]` |
| Ordered + subst (`assist`) | — | 617 / 3.888 | `[191, 196, 118, 112]` |

- Every contrast reproduced to the exact integer: `bs` vs `ax` `+47` (`94/47`, positive in 4/4 cells); `hbs` vs `hax` `+47` (`96/49`, positive in 4/4 cells); `bs` vs `parent` `−180` (`36/216`, with **145/216** losses on parent 1-step proofs and **5** involving timeouts); `hbs` vs `parent` `−86` (`58/144`); `stair` vs `mixed` `+4` (`38/34`); `assist` vs `stair` `+10` (`45/35`, both second seeds tied); `assist` vs `parent` `−12` (`77/89`, `−0.59 pp [−1.86, +0.68]`).

### 2.4 Teacher collection (A1/A2), scaffold (S), and simplification (P)

- **Collection (2,048 statements):** Reproduced exactly at budgets 8, 16, 32: D8 `752 / 844 / 914`, R-LN `381 / 428 / 464`, union `791 / 888 / 950`, distinct path pairs `1,200 / 1,495 / 1,720`, novel vs human `414 / 568 / 681`. Both 64-item 8-expansion prefix audits matched `64/64` on closure and verification. Exactly 2 R-LN rows had `bad_status = 1`, neither closed or verified, and both stayed in the denominator. Collection cost verified: `5.228` GPU-lock h (`18,822.2 s`) and `41.078` CPU core-h (`41.481` with prefix audits).
- **Scaffold (S):** Reproduced exactly: `58 / 85 / 152` on 303 D8 `≥2`-step proofs (`78` rescues from R-LN 32-expansion failures); `8 / 16 / 27 / 50` on 86 `≥3`-step proofs; cost `477.5` GPU-s and `3,809.0` CPU-s.
- **Simplification (P):** Reproduced exactly: `428/428` originals re-verified, `570` deletion checks, `62` shortened (`14.5%`), `28` reduced to 1 move.

---

## 3. Methodology, Leakage, and Code Audit

### 3.1 Leakage and Data Separation — **Clean (with one cross-study boundary to preserve)**

Verified file-level intersections across all archived rosters and streams:
- `panel` (512) ∩ `fresh` (512) = **0**; `panel` ∩ `acq` (2,048) = **0**; `fresh` ∩ `acq` = **0**.
- `panel` ∩ `replay1` (4,225 files) = **0**; `panel` ∩ `replay2` (4,239 files) = **0**; `panel` ∩ `fixed replay` (2,328 files) = **0**.
- `fresh` ∩ `replay1` = **0**; `fresh` ∩ `replay2` = **0**; `panel`/`fresh` ∩ `prune` (375 files) = **0**.
- Zero exact-goal or exact-pair overlap between `proposed_nll` (2,048 rows from the 512 `panel` files) and `replay1` (first 24,576 rows), `mixed1`, or `hax1`. `val_nll` in `fit.py`/`fit_curr.py`/`fit_token.py`/`fixed_fit.py` is purely passive post-fit logging (never used for selection or early stopping).
- Zero occurrences of the five excluded certificate families (`syracuse`, `Brocard`, `RamareSaouter2003`, `TaoFivePrimes`, `WeakGoldbach`) or benchmark names (`miniF2F`, `Putnam`) in `panel`, `fresh`, `acq`, `replay1`, or `replay2`.
- **Two structural caveats to keep explicit:**
  1. `fresh` shares **265 files** with the earlier *fixed-dose* replay streams (`fx_rep1`/`fx_rep2`), because `fresh` was carved out after the fixed-dose study. This causes **zero leakage** for autonomous EI fits (which use `replay1`/`replay2`), provided fixed-dose checkpoints are never scored on `fresh`.
  2. Both `panel` and `fresh` are v0.3.2 **training-split files seen during 4-pass pretraining** by all four parents (as Ralph discloses). They measure retention and cross-file update generalization, not unseen-theorem transfer.

### 3.2 Loss Averaging vs Pretraining — **Root Cause of Forgetting Collapse**

Direct code comparison:
- **Pretraining** (`scripts/train_tacgen.py` on `origin/track-d2-zahedi` L308 & `origin/main` L444/456): `F.cross_entropy(..., ignore_index=-100)` / `reduction="sum" / ntot` — **whole-batch character-weighted**.
- **C1/C1b & Fixed-dose** (`pe_c1b_finetune.py` L128, `fixed_fit.py` L90): `F.cross_entropy(..., reduction="sum", ignore_index=-100) / labels` — **whole-batch character-weighted**.
- **B2** (`scripts/b2_finetune.py` L5–6, L126): `(s / n).mean()` — **per-tactic sequence-mean** (equal weight per tactic).
- **Ralph's `fit.py` (L103) & `fit_curr.py` (L104):** copied B2's per-tactic loss whenever `variant != 'token'`. Only `fit_token.py` (`K`) restored `loss.sum() / n` (whole-batch character-weighted), while simultaneously enabling `torch.use_deterministic_algorithms(True)`.

Why per-tactic averaging was catastrophic on v0.3.2 (`ALL` view):

| Data stream | Rows | Bare `by` (row% / char%) | All non-exec fragments (row% / char%) | Multiline rows |
| --- | ---: | ---: | ---: | ---: |
| `replay1` (first 24,576) | 24,576 | 10.42% / 0.87% (**12.0×**) | 23.34% / 6.27% (**3.7×**) | 4,027 (16.4%) |
| `hax1` / `tax` (A+x) | 8,192 | **22.69%** / 1.81% (**12.5×**) | **28.41%** / 3.08% (**9.2×**) | 2,357 (28.8%) |
| `hbs1` (B-samp 32) | 8,192 | 15.52% / 1.38% (**11.2×**) | 21.35% / 2.88% (**7.4×**) | 1,659 (20.3%) |
| `mixed1` / `tmix` (verified) | 8,192 | **0.00%** / 0.00% | **1.35%** / 1.40% | 644 (7.9%) |

Optimization diagnostics on `d1` (512 steps, identical batches & resumed AdamW state):

| Run | Weighting | Mean train loss | Mean grad norm | Steps clipped (`>1.0`) | Held-out NLL Δ | Panel verified |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `d1-hax` | Per-tactic | 0.2260 | 1.561 | **506 / 512 (98.8%)** | +0.01251 | 168 |
| `d1-mixed` | Per-tactic | 0.2250 | 1.551 | **506 / 512 (98.8%)** | +0.01140 | 188 |
| `d1-tax` | Per-char | 0.0832 | 0.504 | **1 / 512 (0.2%)** | −0.00036 | 198 |
| `d1-tmix` | Per-char | 0.0845 | 0.545 | **2 / 512 (0.4%)** | +0.00093 | 222 |

**Implication:** The 3,000-step and 512-step `ax`/`early`/`bs`/`hax`/`hear`/`hbs`/`mixed`/`stair`/`assist` forgetting tables do not show that B-samp or 512 steps inherently cause forgetting; they show that switching a character-weighted `ALL`-pretrained checkpoint to per-tactic loss amplifies short non-executable syntax wrappers (`by`, `]`, `·`, `;`) ~10–12× and drives the optimizer into continuous gradient clipping. Moreover, the ordering `mixed (603) > hbs (543) > hax (496)` under per-tactic loss tracks their practice-slot fragment shares (`1.4% < 21.4% < 28.4%`) almost monotonically.

### 3.3 Confounds, Unmatched Controls, and Multiple Comparisons

1. **`ATOM`-vs-`ALL` confound in `d1-tmix` (222) vs `d1-tax` (198):** Because `A+x` draws from v0.3.2 `ALL` at verified-proof states (heavily root theorem goals), 900/1,239 (72.6%) of `A+x` states contain the bare non-executable `by` token (`22.7%` of `d1-tax` practice rows; `28.4%` total fragments; `28.8%` multiline wrappers). By contrast, `d1-tmix` is 100% REPL-verified search tactics (`0%` `by`). Pilot 1 (`learning_pilot1_report.md` §13) established that removing `ALL` wrappers alone yields `+1.69 pp` in every seed by raising executable tactic probability mass. Indeed, tactic acceptance rate in search jumped from `16.17%` (`parent`) and `19.15%` (`tax`) to `22.52%` (`tmix`). On January's `ATOM v1.1` parents, `by`/`]`/`·` are already absent from pretraining, so any fraction of `+4.69 pp` due to `ALL → ATOM` cleanup will not repeat.
2. **Missing 512-step pure-replay control:** Neither `H` nor `K` ran a 64-row pure-replay control at 512 steps. `A+x` is not a clean baseline because it over-represents `by`-heavy root states (22.7% `by` vs 10.4% in replay) and samples 3,473 pairs with replacement, whereas `tmix` cycles 1,720 pairs without replacement (~4.76× each) across 255 states that lack human matches in `A+x`.
3. **Normalization + determinism confounded between `H` and `K`:** `fit_token.py` changed both loss weighting and `torch.use_deterministic_algorithms(True)` simultaneously (Ralph acknowledges this). While the 3× grad-norm / 99%-clipping shift makes loss weighting the overwhelming cause, a clean ablation must vary only loss normalization under deterministic mode.
4. **Panel reuse and multiple comparisons:** 40 fits (20,480 evaluations) were scored on the same 512 pretraining-seen files, and only 1 dense seed (`d1`, which started 17 solves below `d2` on this panel) completed `K`. Even though `d1-tmix` vs `d1-tax` (`p = 3.03e-6`) and vs `d1-parent` (`p = 2.55e-5`) survive Bonferroni over 40 tests, statistical significance on one seed of one reused panel does not establish cross-seed, cross-architecture, fresh-panel, or benchmark transfer.
5. **Minor LR-schedule implementation detail:** In `fit_curr.py` and `fit_token.py` L139, `lr = peak * min(1., u/64, (513-u)/64)` keeps step 449 at peak (385 flat steps) and ends step 512 at `peak/64` rather than `0`. Harmless because matched across arms, but worth making exact in new code.

---

## 4. Alignment of Ralph's §4–5 Recommendations with January Decisions & 4.37 Pin

- **Addenda 1–9 compliance:** Ralph's §4 aligns well with Addenda 2–9 (`ATOM v1.1`, `sqrt` family weights, inlined helpers counted once per family, target-preserving 1,200-char projection, five excluded certificate families, v0.6 freeze 5 Jan, pretraining 6–14 Jan, posttraining ~24 Jan, `v0.5-clean` fallback caveats).
- **Checkpoint averaging vs AdamW state (§4):** Ralph's warning that last-3 averaged checkpoints lack matching AdamW moments—and his advice to branch EI/controls from an unaveraged checkpoint with its own moments (while reporting the averaged baseline separately) or recalibrate a fresh optimizer—is **correct and essential**. Phase 2 should directly test fresh AdamW on averaged weights vs resumed AdamW on a single checkpoint.
- **Lean 4.37 harness gap (Eagle check-ins 57–60):** Since Ralph closed, Eagle found and patched two critical 4.37 bugs in `prover_euler/pe_lean437.py`: (i) Lean 4.37 prints ``declaration uses `sorry` `` with backticks, which silently disables the legacy cold verifier's `'sorry'` check; and (ii) Mathlib `0c200c9b` module headers (`module`, `public`/`meta import`) reject the FIFO driver unless stripped to plain files (yielding 692/710 exact goal-equivalent dev targets and 244/244 Valid targets). Any Phase 2 and January 4.37 harness must incorporate `pe_lean437.py` and test `sorry`/wrong-proof rejection explicitly.
- **Compute budget & Fred's Pilot 2 update (§5):** Ralph's `65–130 GPU-h` / `350–1,050 core-h` planning envelope for four 100M parents is a reasonable starting range, with two refinements:
  1. Fred's Pilot 2 wave-1 result (`f7e85b3c`, 31 Dec) found depth training at `r̄ = 12` gave no solve gain over `r̄ = 3` (`216` vs `215` of 1,420) at 3.25× FLOPs and recommended keeping small `r̄`; if adopted, the deep-recurrent inference latency tail Ralph feared in §5 shrinks markedly.
  2. Ralph's §5 table prices evaluating all 16 checkpoints on both 512 fresh files **and** 244 Valid targets at `B = 32` (`12,096` searches), contradicting his own §4.6 rule to lock one candidate on fresh families before checking Valid. Restricting Valid to `{parent, replay, locked EI}` saves ~25% of Valid compute and avoids Valid multiplicity.
- **Promotion gate power (§4.6):** Requiring positive paired 95% lower bounds vs both parent and replay, plus positive direction on both seeds per architecture, has an approximate minimum detectable effect of `~2.0–2.5 pp` on `n = 512 × 2 = 1,024` cases (at ~10% discordance). That is appropriately conservative for a promotion gate and prevents shipping search noise.

---

## 5. Claim-by-Claim Audit Classification

### Confirmed
- **Archive custody & integrity:** All 159 Drive objects (8,297,990,440 bytes), `handoff-final.tar.gz`, `SHA256SUMS`, `JANUARY_RECIPE.md`, and 1,047/1,047 internal manifest files across 85 downloaded archives verified with zero mismatches.
- **All headline evaluation tables & CIs:** D8 s1 character-weighted (`194 / 198 / 222 / 225 / 224`; `+4.69 pp [2.73, 6.84]` vs A+x; `+5.47 pp [3.13, 8.01]` vs parent), fixed-dose train (`629 / 630 / 650`, `71/51`) and Valid (`174 / 176 / 183`, `33/26`, `+0.72 pp [−0.72, +2.25]`), 3,000- and 512-step forgetting tables (`629 → 402/448/449`, `496/524/543/603/607/617`, `145/216` 1-step losses, `5` timeouts, diversity `5.19 → 3.00`), teacher collection (`752/381/791` → `914/464/950`, `1,720` pairs, `681` novel), scaffold S (`152/303`, `78` rescues), and simplification P (`62/428`, `28` to 1 move).
- **File-level separation within autonomous EI:** Zero overlap among `panel`, `fresh`, `acq`, `replay1`, and `replay2`; zero benchmark or five-certificate-family contamination; passive `val_nll` only.
- **Deterministic warmup fix:** Enabling `torch.use_deterministic_algorithms(True)` eliminated the 63/64-step warmup divergence seen in `H`.
- **Technical advisories in §4:** Whole-batch character-weighted loss, checkpoint-averaging vs AdamW-state caution, re-replaying simplified proofs from scratch to rebuild states, excluding the five certificate families, and keeping Valid/Test strictly out of selection.

### Not Reproduced (Missing Evidence / Untested)
- **Generalization of character-weighted shuffled EI (`tmix`):** Never tested on `D8 s2`, `R-LN s1`, `R-LN s2`, the untouched `fresh` 512 panel, or miniF2F Valid.
- **Character-weighted B-samp (`tbs`) and pure-replay control:** Cancelled or never run at 512 steps.
- **Effect of `tmix` on an `ATOM`-trained parent (or against an `ATOM`-filtered human control):** Unmeasured because v0.3.2 is `ALL`-style.
- **Proof simplification (`P`), adaptive difficulty curriculum, and verified-reward RL in actual training:** Only diagnostic/offline counts exist; zero student fits ran on simplified paths, adaptive scheduling, or RL rewards.
- **Resumed AdamW vs fresh AdamW on averaged checkpoints:** Unmeasured.

### Disagree (or Qualify Substantially)
- **Interpreting the 3,000/512-step tables as "training too aggressively erased earlier solves" / B-samp failure:** Disagree as framed. The primary cause was the unintended switch from pretraining's character-weighted CE to B2's per-tactic loss on an `ALL` corpus, which amplified `by`/`]`/`·` fragments ~10–12× and clipped 99% of steps. Even pure-human `d1-hax` collapsed by 30 solves relative to character-weighted `d1-tax` on the exact same 512 batches.
- **Treating `d1-tmix` (222) vs `d1-tax` (198) as clean evidence of EI superiority over human labels:** Disagree. `d1-tax` had `22.7%` bare `by` and `28.4%` non-executable fragments (plus `28.8%` multiline containers) vs `0%` `by` in `d1-tmix`. A large but unmeasured share of the `+4.69 pp` gap is confounded with `ALL → ATOM` executable-tactic cleanup.
- **Treating `75%` replay and deferring all RL until after a January Round 1 as already settled:** Qualify. Starting conservative is sensible for a tiny 1.7k-pair pool, but our 1–8 Jan ribeiro window should actively test replay ratios (e.g., 75% vs 50% vs 10–25%), proof simplification, and verified-terminal-reward RL (GRPO/RLOO/filtered REINFORCE with replay anchor) so the January preregistration has empirical evidence rather than a guess.
- **Budgeting Valid at `B = 32` for all 16 checkpoints in §5:** Disagree. Evaluate only `{parent, replay, locked EI}` on Valid after freezing the candidate on fresh families.

---

## 6. Verdict for January Posttraining and Phase 2 (1–8 Jan)

### Carry Forward
1. **Whole-batch character-weighted cross-entropy** (`sum(CE) / total_supervised_chars` across all microbatches/devices), matching pretraining and C1b, with deterministic training enabled for paired ablations.
2. **Simple shuffled verified-path EI** as the baseline EI method (drop staged ordering `tord` and assisted-boundary substitution `tassist` as primary complexity unless a clean multi-seed signal later emerges—neither beat `tmix` meaningfully: `+3 [−0.78, +2.15]` and `−1 [−1.95, +1.56]`).
3. **Strict triple-baseline discipline in every experiment:** unchanged parent + pure-replay control + matched human control (filtered to executable `ATOM`-style tactics so the `ALL`-fragment confound is eliminated!), reporting gains/losses, 1-step losses, multistep gains, diversity, acceptance rate, and NLL drift.
4. **Two-collector acquisition (`B = 32` with `B = 8` prefix logging)** and **one-pass proof simplification with full from-scratch state replay** as cheap high-leverage candidates to validate in Phase 2.
5. **Eagle's Lean 4.37 shim (`pe_lean437.py`)** and explicit `sorry`/wrong-proof rejection checks for every 4.37 evaluation.

### Drop
1. **Per-tactic sequence-mean loss** (retired permanently for character-level tactic policies).
2. **Staged distance-to-closure ordering (`stair`/`tord`) and single-boundary substitution (`assist`/`tassist`)** as default complexity (added code/schedule surface with zero replicated gain over shuffled EI).
3. **Game benchmarks (`NNG4`/`RealAnalysisGame`) and v0.3.2 3,000-step `1e-4` fresh-AdamW recipe** (retired).
4. **Evaluating all exploratory variants on miniF2F Valid** (Valid is locked-candidate transfer only; Test remains sealed).

### Test First in Phase 2 (1–8 Jan on Ribeiro)
1. **Experiment 1 (4.37 harness + clean 4-seed replication & confound-disentanglement):**
   - Stand up and verify the **Lean 4.37.0-rc2 / Mathlib `0c200c9b`** search & verification environment on ribeiro (incorporating Eagle's `pe_lean437.py` sorry-backtick fix and plain-file header handling, verified to reject `sorry` and injected wrong proofs).
   - Replicate character-weighted shuffled EI across **all 4 December seeds (`D8 s1/s2`, `R-LN s1/s2`)** under deterministic training, adding the missing **pure-replay control** AND an **ATOM-filtered `A+x` human control** (removing `by`/`]`/`·`/non-atomic wrappers) to separate true EI gain from `ALL → ATOM` cleanup! Also test **character-weighted B-samp** (`tbs`) and **fresh AdamW vs resumed AdamW** (critical for January's last-3 averaged checkpoints).
   - Freeze the winning EI config before touching the untouched 512-file `fresh` panel and 4.37 miniF2F Valid.
2. **Experiment 2 (EI levers — simplification, replay ratio, and dose):**
   - Test **1-pass proof simplification with fresh state replay** vs unsimplified verified paths, and **replay fraction** (`75%` vs `50%` vs `25%`) + **exposure cap / multi-round vs single-round**.
3. **Experiment 3 (Verified-terminal-reward RL & adaptive curriculum pilot):**
   - Once Experiment 1 establishes a clean EI baseline, run a preregistered pilot comparing **verified-terminal-reward RL** (e.g., GRPO / RLOO / negative-aware failure-contrastive updates using Eagle's real Lean error logs, anchored with supervised replay / KL) and **adaptive difficulty weighting** (NanoProof matchmaker) against matched-compute shuffled EI on the same 4.37 pipeline.
