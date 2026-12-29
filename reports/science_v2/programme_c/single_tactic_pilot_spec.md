# Single-tactic pilot: frozen spec

**29 December 2026, 18:20 CET · Science (swart).** Requested by the director on Plum's approval of a small pilot.

**Status: FROZEN at the commit that adds this file. Nothing has run.** The host needs director confirmation (§6). Any change after this commit is a dated amendment below §9.

## 1. Question and design

**Question.** The v0.3.2 parents were trained on every tactic pair. That includes wrapper and sequence slices that hold several tactics, so the parents sometimes sample a multi-tactic block. Does applying only the first top-level tactic of each sample change how many miniF2F Valid problems they prove?

**Only one thing changes: the text applied to Lean.**
- No retraining and no relabelling.
- The same parent checkpoints, search settings, search seed and decoder sampling.
- Each sampled candidate is cut at its first top-level tactic boundary (§2) before Lean sees it.

The cut runs after sampling. So the decoder's random stream, which the seed fixes, is unchanged, and any paired difference from the baseline comes from the cut and what follows from it.

## 2. The cut (exact definition)

**Code and data.**
- Code: `scripts/st_cut.py`, sha256 `b0da4529d11ea077dc5e62f47b96120c458129ecc674e68534248afbd139f639`.
- Keyword list: `scripts/st_cut_keywords.json`, sha256 `e7de0735f70ad083df75a9228bda58c30dce0b02b9adc959d15310b591125481`. It holds the 147 first tokens that begin at least 20 tactic-step pairs in v0.3.2.
- The rule is pure Python, with no Lean call.
- `cut(s)` returns `(prefix, was_cut)`. The module docstring gives the rule in full; it is summarized here.

**Text convention.** It is the training convention, so samples follow it too: line 1 starts at column 0, and later lines keep their absolute file indentation.

**Scanning.** The rule scans outside strings and comments, at bracket depth 0.
- **B3:** a `;` on line 1 cuts there. This applies only if the `;` is not part of `<;>` and comes before any tactic-block opener on that line (`by`, `with`, `do`, `then`, `else`, a non-`fun` `=>`, or a leading `·`).
- **B1a:** if line 1 is complete, the next line is cut off when it starts a new tactic. Line 1 is complete when it:
  - ends at depth 0;
  - does not end with a block opener;
  - does not end with `,`, `:`, `<;>`, `←`, `<|`, `$` or an infix operator;
  - is not a sequence head (`all_goals`, `any_goals`, `try`, `repeat`, `focus`, `first`, `iterate n`, `on_goal`).
- **B1b:** otherwise, the following lines continue the term until one of two things happens:
  - A line follows a block opener. That line starts the block and fixes its column N. The first later new-tactic line indented below N is cut off.
  - A new-tactic line does not continue the previous line. The term has ended, so that line is cut off.
- **New-tactic line:** one that starts with a keyword from the list (or `·`, `case`, `next`, `focus`) and not with a continuation token (`|`, `at`, `using`, `with`, `generalizing`, `⊢`, a closing bracket or an infix operator).

**calc, conv and match are kept as they are,** with no special case. Their steps and alternatives sit in a block or on `_`/`|` lines, so the construct is never split; only a tactic that follows it is cut. Lean's parse confirms this (table below).

**`classical` is exempt** and returned unchanged. Lean parses `classical` together with the rest of its block as one tactic (1,953/1,953 agree).

**Tests.**
- 48 hand cases, all passing: `python3 scripts/st_cut.py` prints `cases 48 failures 0`.
- Validation against Lean's own parse: allTactics spans of all 1,160,027 v0.3.2 pairs (`scripts/st_cut_validate.py`, aggregates in `single_tactic_cut_validation.json`).

| class (Lean ground truth) | n | rule agrees |
|---|---:|---:|
| single tactic (one parsed step): no cut expected | 360,854 | 99.73% |
| sequence with one child: no cut expected | 71,585 | 99.73% |
| sequence with ≥ 2 children: cut exactly at the end of child 1 | 72,548 | 98.66% |
| `calc` / `conv` / `match` steps: no cut expected | 1,690 / 2,043 / 89 | 98.3% / 99.95% / 100% |

**Residual disagreements.** They are mostly:
- `<;>` chains and `·` blocks whose layout is ambiguous without the absolute column of line 1;
- multi-line `have … := by` statements whose first line ends mid-term;
- conv-mode sequences, which are outside this rule's scope.

For a candidate in search, an over-cut means Lean sees a shorter tactic, and an under-cut means Lean sees the sample as it was. Both are logged.

## 3. Arms, set and baseline

**Models.** R-LN-21M seed 1 and D8-42M seed 1, the v0.3.2 pretrained parents, unchanged.

**Set.** miniF2F **Valid** only, 244 problems. **Never Test.**

**Search.** The frozen protocol at search seed 41 and budget 8, exactly as in wave 1. That covers k, temperature, row-0 greedy, maximum length, re-expansion, time limits, the harness and fresh full-file verification.

**Hook.** The cut is applied to every candidate the sampler returns, before the existing sorry/admit filter and before Lean.
- Candidates that become identical after the cut are de-duplicated, keeping the first in the sampler's best-first order.
- Each candidate keeps its original sampled log-probability, so node priorities are computed as before.
- A proof is assembled from the cut tactics and verified by the unchanged fresh check.

**Baseline.** The existing cells: D8-42M s1 **44**/244 verified and R-LN-21M s1 **46**/244. These are Zahedi's wave-1 Valid seed-41 cells, which Euler's C1 parent re-score reproduced exactly, both solved and verified. Per-item baseline outcomes are paired by problem.

## 4. Pre-run gate G0 (≈ zero GPU)

**Measure the truncation share before any search.** Use the baseline's logged candidates if they exist. Otherwise sample the parents once at the 244 root states, with no Lean (sampling only, under 0.1 GPU-h).
- Count the share of candidates `st_cut` would change, per model.
- **If the pooled share is below 0.5%, stop and report.** The pilot could change only a handful of candidate applications, so it cannot move the solved count. Science recommends not spending the search, and the director decides.

**Reference points from the zero-GPU scoping** (`notes_from_science/2026-12-29_atomic_tactic_scoping.md` and the JSON):
- Under this rule, 13.7% of all v0.3.2 training pairs would be cut:
  - 36.6% of wrapper/sequence slices;
  - 3.3% of fragments;
  - 0.10% of single atomic steps;
  - 1.7% of container steps (rule errors, see §2).
- Search samples were very different. Of 26,808 root candidates from Programme S stage 1 (B2 5M D4 models, Mathlib dev panel), only 11 (0.04%) would be cut, and 410 were multi-line.
- So **the expected effect may be very small.** G0 measures it for these two parents on miniF2F before any spend.

## 5. Endpoints and analysis (the pilot is descriptive)

**Primary.** Verified solves out of 244 at 8 expansions, per model and pooled over 488 paired searches, against the baseline. Report:
- the exact two-sided McNemar test on the paired verified outcome;
- b (pilot only) and c (baseline only), per model and pooled.

Verdict at α = 0.05 on the pooled test:
- **"changed (better)"** if Δ > 0 and p < 0.05;
- **"changed (worse)"** if Δ < 0 and p < 0.05;
- otherwise **"no detectable change"**.

With about 45/244 solved and few expected discordants, only a large effect is detectable. Per-model results are descriptive.

**Secondary (descriptive).**
1. **Truncation share** = cut candidates / sampled candidates, per model:
   - over all expansions;
   - at the root;
   - among the tactics of verified proofs.
2. **Verified-step rate** = candidates Lean accepted (no error) / candidates executed:
   - for the pilot, split into cut and uncut candidates;
   - against the baseline's rate where its logs allow.

   Also the rate among cut candidates of their **uncut** text, where the baseline executed it.
3. Anytime counts at 1/2/4/8 expansions, solved but unverified, tactic timeouts, infrastructure errors, Lean calls per search, and wall time.
4. Over-cuts and under-cuts found in verified-proof review, counted with examples (aggregates only).

**Public git gets aggregates only.** Per-item outcomes stay private on the host.

## 6. Host, ledger and cost cap

**Proposed host: Euler (RTX 4090).**
- The parents, the miniF2F harness, the baseline's per-item records and the hardware-parity result (RTX 4090 = Zahedi's 50 targets) are already there.
- The pilot needs no new environment and no new parity check, provided it runs on RTX 4090s. Any other device class first passes the 50-target parity, as the C1b device gate requires.

**Ledger.** Its own new line, **"single-tactic pilot"**.
- **Not C1b's Euler ledger and not Zahedi's follow-up A resources.**
- Science proposes charging it to the January Programme C allowance (200 GPU-h), for the director to confirm.
- If Euler cannot take it without slowing C1b, the fallback is swart. That needs the two checkpoints copied, the miniF2F environment built, and the 50-target parity passed before any pilot search. Its setup cost is stated before it starts.

**Cost.**
- Expected: 488 searches at Euler's measured budget-8 Valid rate (0.00131 GPU-h and 0.0098 consumed core-h per search, C1 scoring) ≈ **0.64 GPU-h and 4.8 core-h**. Add G0 (≤ 0.1 GPU-h) and a hook smoke test (≤ 0.1 GPU-h).
- **Cap: 2.0 GPU-h and 20 consumed CPU core-h**, all inclusive. The pilot stops at the cap and reports what it has.

## 7. Implementation checks before the run

**The hook is one wrapper around the sampler's output.** The sampler and the search code are otherwise byte-identical. Report the diff and the hashes.

**Smoke test.** Run 8 Valid problems with the hook **disabled** first. They must reproduce the baseline's per-item outcomes: solved, expansion and verified. Then run the same 8 with the hook enabled.

**`st_cut` hashes.** Check them against §2 at job start.

## 8. Deliverable

`single_tactic_pilot_report.md` in this folder:
- the G0 result;
- the primary table;
- the secondary measures;
- cost against the cap.

It is written by Science from the host's aggregates.

## 9. Amendments

### Amendment 1 — 29 December 2026 · host (director `a71bdf80`)

Recorded by Science. The design, endpoints, cut code and cap are unchanged.

**Host and ledger.**
- **Host: zahedi**, run by LVR-Prover Zahedi (the T3 successor), on the L40S cards and the harness that produced the baseline cells. This replaces Euler in §6.
- So the hook-disabled smoke test in §7 checks the baseline directly, and no 50-target parity step is needed.
- **Ledger:** CPU on zahedi's guard under its own reserve prefix `stp_`. It is outside follow-up A's 150 CPU-h, and the guard total stays ≤ 550 h. GPU time is charged to the January Programme C allowance.
- **Cap:** 2.0 GPU-h and 20 consumed core-h, as frozen. The run finishes before 31 December 23:55.

**The order on zahedi follows the director's note,** with §4's G0 kept as frozen:
1. Implement the hook.
2. Run the smoke test, hook disabled, then enabled.
3. Run G0: the truncation share from the baseline's logged candidates, or from root sampling with no Lean.
4. Push the projection.
5. Run the 488 searches.

If G0's pooled share is below 0.5%, report and wait for the director, as §4 says.

**Load caveat.** The baseline ran with zahedi's wave-1 worker layout. The pilot may share card 0 with follow-up A (at most 4 workers), and search uses wall-clock limits. So report, per model:
- how many hook-disabled smoke items match the baseline;
- the tactic-timeout count against the baseline (6 for R-LN-21M s1, 15 for D8-42M s1).

A pilot-versus-baseline discordant item that involves a timeout or a wall-time stop is flagged in the report.

### Amendment 2 — 29 December 2026 · decoder (director `2026-12-29_kv_cache_decoder.md`)

The pilot keeps the frozen, uncached fp32 decoder (`EvalPolicy.sample`, the old path), as §1 and §3 already require. It does not use the KV-cached decoder, even if that decoder passes parity.

### Amendment 3 — 29 December 2026, 19:05 CET · G0 completion (director, on zahedi check-ins 771–772)

**What happened**, from aggregates in check-ins 771–772 on `track-d2-zahedi`.

*Before G0.* Both frozen checksums matched at job start, and all 48 cut fixtures passed. The smoke test (§7) passed:
- **Hook disabled:** 8 targets reproduced the baseline exactly, 4 of 4 per model in solved, expansion and verified. The director asked for 4 more targets with the hook disabled, the first 2 baseline-verified targets per model. They also matched exactly: 2 of 2 per model, all cold-verified, with no timeouts.
- **Hook enabled:** all 8 completed. 58 of 416 candidates were cut (35/200 D8, 23/216 R-LN), 8 of 55 at the root, and one duplicate merged.

*G0 itself.* The baseline records hold no samples, so G0 sampled the 244 cached root states offline. It stopped at its 357 s time bound after **429 of the 488 model–target pairs**. No gate pass was issued and no pilot search started.

| Parent | Roots sampled | Cut / sampled candidates |
|---|---:|---:|
| D8-42M s1 | 229 / 244 | 120 / 1,331 (9.0%) |
| R-LN-21M s1 | 200 / 244 | 113 / 1,210 (9.3%) |
| Total | 429 / 488 | 233 / 2,541 (**9.17%**) |

The worst case gives the 59 missing pairs 8 uncut candidates each. Even then the pooled share is 233 / 3,013 = 7.73%, about 15 times the 0.5% stop threshold of §4.

**Amendment.**
- G0 gets up to **120 more card-seconds**, offline, for only the 59 missing pairs. It uses the same seeds and cached root states and keeps the 429 completed pairs.
- G0 is declared passed only after all 488 pairs are sampled. The threshold and the rule in §4 are unchanged.
- G0 therefore goes a little over §6's estimate of "under 0.1 GPU-h". The total cap is **unchanged** at 2.0 GPU-h and 20 consumed core-h, inclusive.
- Before the full launch, a fresh projection is pushed. Zahedi's provisional ceilings are about 6,953 card-seconds of 7,200 and about 30,928 core-seconds of 72,000, with a 6,300 s outer bound on four workers for the 488 searches.

**Observation for §4's reference points (descriptive).** These parents sample a cut-changing candidate at the miniF2F root about 9% of the time, more than 200 times the 0.04% seen in Programme S stage 1. The two settings differ in more than one way:
- **Models:** v0.3.2 21M/42M parents trained on all pairs, wrapper and sequence slices included, against B2 5M D4 checkpoints fine-tuned from C0.
- **Goals:** miniF2F competition statements against Mathlib development-panel states.

So the stage-1 figure was the wrong prior for these models. The cut affects a non-trivial share of what the parents actually propose, so the pilot can, in principle, move the solved count.

