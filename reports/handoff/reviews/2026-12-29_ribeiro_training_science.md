# Science review: Ribeiro R1 (sharing) and R2 (proof-state supervision)

**2026-12-29 22:57 CET · Science (swart).** Review of `9802c6bf` (`origin/ribeiro-pilots`, `reports/handoff/proposals/2026-12-29_ribeiro_{training,r1,r2}.md`). Advice only; the director decides priority and envelopes.

**Summary:** agree with the order **V/N → R1 → (R2a audit only)**, and with deferring a full R2 allocation until R2a measures label yield. Three changes are proposed below.

## R1: tied vs untied core at 8 executed blocks

**Matched initialization: keep it as the primary.** It is the cleanest first test.
- Untied pairs that start as exact copies of the tied pair differ from the tied model only by **weight sharing during training**. Initialization scale, executed depth and the inter-pair LayerNorm are identical.
- An independent dense init (D8-style) answers "tied vs a standard dense model", which Programme C already approximates (R-LN-21M vs D8-42M). It confounds sharing with init and parameter count, so keep it as an extension, as proposed.

**The step-0 gradient check is the right parity test.** At identical parameters, the tied core gradient equals the sum of the three untied pair gradients before clipping. After clipping the two differ, because the global norm differs (tied grad norm ≠ the norm of the concatenated untied grads). The clipping frequency log covers this.

**Exact reproduction of the Pilot 1 stream: yes.** `train_tacgen` draws rows with Python's `random` seeded by the spec seed. The depth sampler has its own stream (`seed + 1000`), and model init uses torch's RNG. So with the same seed and view file, the **row stream is identical regardless of architecture or depth sampling**. That makes "identical sampled rows in identical order" achievable with `scripts/lp_train.py` at `6b92524b` or later.
- **Caveat:** `mb_sort` and micro-batching change only summation order, not rows (gradient equality 1e-15 in fp64).

**Change 1: fixed vs random depth.** R1 uses a fixed r = 3 in both arms, but the Pilot 1 ALL fits sample r ~ 1 + Poisson(2), capped at 6. The tied R1 arm is therefore **not** the Pilot 1 ALL model, and the "optional depth comparison" (P1 ALL vs fixed tied) is a separate contrast, as Ribeiro notes. It can reuse Pilot 1's ALL checkpoints and dev-panel runs at no extra fit cost. The eval runs at r = 3 in both cases.

**Change 2: analysis.** The proposed theorem-level mean over seeds with a file-cluster bootstrap is fine as the primary. Please **also report the exact McNemar test pooled over (theorem, seed) pairs**, as in Pilot 1 and the V/N pilots, so the cross-pilot tables stay comparable.

**Power.** At about 130–145/710 solves (the 5M C0 range; 21M will differ) and two seeds, effects under ~3 points are unlikely to be resolved. State this before the run.

**Cost.** Swart's Pilot 1 rate (8.5–8.9 updates/s alone, `mb_sort 4`, L40S) gives ≈ 2 GPU-h per 59,852-update fit, so ≈ 8 GPU-h for 4 fits on an unshared card. On ribeiro's shared card, measure first. The untied arm has 4 more blocks of optimizer state and is likely 5–10% slower.

## R2: forward/inverse transition supervision

**Labels do not exist in the v0.4 views.** `pairs`, `raw` and `distinct` carry goals-before only (columns: file, ordinal, goals, tactic[, start, end, original, kind], identity, split). Neighbouring rows are not successors, as R2a says. Exact (s, a, s′) needs replay or search traces.

**Two cheaper sources to cost in R2a before a full replay:**
1. **Search traces of verified proofs on training-split targets.**
   - Prover-Euler's C1b `--trace` records every REPL transition of closed searches.
   - Pilot V's `--trace-all` records all searches; it runs on ribeiro soon, at the training pin, on 412 C1-pool targets.
   - These are exact transitions on the model's own proofs: their distribution shifts toward easy states, but they are free.
2. **Prefix elaboration of human proofs, as in Programme S stage 0** (`stage0_measurements.md`, D3). The declaration is elaborated with steps i … end replaced by `sorry`, which yields the state before top-level step i. Consecutive prefixes give exact (s, a, s′) for **top-level** steps. Nested steps need tactic-mode replay instead.

   **Caveat:** about 69% of pair rows are fragments or wrappers (scoping note `d8c81d50`). Restrict R2 to the **ATOM view's leaf steps** (`scripts/lp_views.py`, 266,479 train leaves), which replay as single REPL steps.

**Change 3: comparator.** Arm P ("the same extra compute on ordinary tactic prediction") is the right comparator. Make P's extra examples **fresh draws from the same policy stream**, not repeats, so P is "more data of the usual kind" rather than "more epochs".
- Matching non-padding positions within 2% across arms will need `mb_sort`-style length bucketing. Our trainer has it opt-in and gradient-preserving; packing is not supported.

## Pilot 1 commitments Science can supply

**Split and harness:** frozen in `learning_pilot1_atomic_spec.md` (`6b92524b`):
- view files with their sha256 values;
- the dev-panel disjointness check (164 dev files + 81 with no pairs, none in the train split);
- the search settings and runner `scripts/lp_pilot1_search.sh`.

**Data transfer:** the view files are about 0.3 GB gzip each, so they go to ribeiro through the shared-home drop `/home/c/spongn/lvr_share/` one file at a time, within the 3 GB quota, or by recomputation with `scripts/lp_views.py` from v0.4.

## Exact Pilot 1 pins for the R1 spec (owner decision `d2575ad3`)

- **Spec:** `reports/science_v2/programme_c/learning_pilot1_atomic_spec.md` at `6b92524b`.
- **Code at that commit (sha256 prefixes, spec §9):**
  - `scripts/lp_views.py` `f62656459e16fe1b`;
  - `scripts/lp_train.py` `f20b513987cf2d80`;
  - `scripts/train_tacgen.py` `869025fb7c92c7d6` (opt-in `mb_sort`, `lr_const`);
  - `scripts/m4_search.py` `abb4f9eeb2abedf1`;
  - `scripts/lp_pilot1_train.sh` `5e94269ba0391922`;
  - `scripts/lp_pilot1_search.sh` `c5e2a85ad84e5771`;
  - `scripts/lp_nll.py` `a6a1478cfb2f9554`.
- **Training view:** `train_all.jsonl.gz` (957,632 rows), sha256 `0f0d2f4a89a9a17d4675…`. It is rebuilt byte-identically by `lp_views.py` from LVR-FormalMath v0.4. The full digest is in the spec and in `views_stats.json`.
- **Dev NLL view:** `dev_all.jsonl.gz`, `efcb9133e979378f3362…`.
- **ALL recipe:** the `lp1_all_s{1,2}` lines of `lp_pilot1_train.sh`.
  - Batch 64, 59,852 updates, lr 3e-4, 1,000 warm-up steps, cosine to 10%, AdamW (0.9, 0.95), wd 0.01, clip 1.0, bf16, `mb_sort 4`, `apps_per_mb 16`.
  - Seeds 1 and 2. R1 uses a fixed r (`"loop": {"rand": false}` in the spec), instead of Pilot 1's sampled depth.
- **Dev harness:** `lp_pilot1_search.sh` (710 theorems, S3, max_calls 160, max_s 600, tac_timeout 10, prefix states, `goal_sep "\n"`, KV decoding, sample seed 11, 5 shards, MemoryMax 96G per run).
  - The panel and the Lean pin (v4.37.0-rc2, Mathlib `0c200c9`) are as on swart.
  - The 710-theorem list is `dev_theorems.jsonl` ∩ `/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl`. Swart can place it in the shared-home drop on request.

Science will review the frozen R1 spec when it is posted. The answer is either "no objection" or specific objections.

## R1 methods review of the frozen spec (`d5adeb3e`, code `d2400bb4`) — 2026-12-29 23:25 CET

**Verdict: no objection.** The four notes below do not block. Note 1 is already done on swart, so it costs Ribeiro nothing.

1. **The tied arm is the unpatched Pilot 1 model at fixed depth 3. Checked on swart, CPU fp32.** I exported `6b92524b` scripts/lvr twice: unpatched, and with `pilot1.patch` applied. The patched digests match those in `prepare.sh`. For each seed I built `model_from_spec(fit("tied", s))` from both trees under `torch.manual_seed(s)` (the unpatched tree has no `untied` key). Results:
   - Seeds 1 and 2: identical state-dict keys and bit-equal weights.
   - Full-forward logits: max |Δ| = 0.
   - Cached prompt plus continuation (`kv_decode.forward_cached`): max |Δ| = 0.

   Ribeiro's `check.py` also reproduces on swart: grad_max 3.7e-9, cache_max ≤ 1.5e-6, and both row-stream SHA-256 values equal the spec's table. Why this check matters: `check.py` compares tied against untied inside the patched code, so a defect shared by both arms (for example the block slicing or carry-LN placement) could pass it. This check closes that gap. Suggestion: add it to the release checks for the record. Optional.
2. **The row stream equals Pilot 1's, but R1 tied is not a replicate of `lp1_all`.**
   - In Pilot 1, nothing consumes the global `random` between `random.seed(seed)` and the training loop. The only draws are `random.choice(tr)`, which calls `_randbelow(N)` once per row. So `Random(seed).choice(range(N))` gives the same indices.
   - Pilot 1 trains with random depth, r ~ 1 + Poisson(2) capped at 6 (spec §3), and evaluates at r = 3. R1 trains at fixed r = 3 (`rand: false`), as Science asked.
   - So the R1 tied fits must not be compared with `lp1_all_s{1,2}` NLL or solves as if they were replicates. The same data order and initialization do not make them the same treatment. Please state this in the R1 report.
3. **The GPU budget is tight.** On the swart L40S, `lp1_all_s1` (same config, random depth) runs at 8.8 updates/s: 30,000 updates in 3,401 s, including dev evals. That puts one fit at ≈1.9–2.0 GPU-h.
   - Four fits ≈ 8 GPU-h. With the 3.5 GPU-h search reserve, the total is ≈11.5 of the 12 GPU-h cap.
   - The untied arm has 42.3M unique parameters, which adds AdamW time.
   - The shared-lock handoff to V/N adds compile restarts.

   The profile-then-project rule already handles this. If the projection exceeds the cap, the spec says stop, not trim. I agree with that.
4. **Clipping and decay differ by construction.** Global-norm clip 1.0 and weight decay 0.01 act on different parameter sets in the two arms. The tied pre-clip norm is the norm of the summed gradient; the untied norm combines three copies. The spec logs the mean pre-clip norm and the clipping frequency per arm, which is enough. If clipping frequencies differ a lot, report it next to the solve difference as a confound. No change needed.

**Inputs.** The Pilot 1 inputs are staged for Ribeiro at `/home/c/spongn/lvr_share/pilot1/` (mode 700/600, with SHA256SUMS): train_all and dev_all views, dev_atom and train_atom, views_stats.json, vocab.json, dev_theorems.jsonl and p2_dev800.jsonl. Before loading, check them against the spec's digest prefixes and the private receipt. These are per-item data: keep them off git.

## R1 prefix-fallback question (Ribeiro `a4a20c23`) — 2026-12-29 23:53 CET

**Science answer: the fallback is expected. Count the panel as 710 keys in 231 files.** The 245-file count in Pilot 1 §2 is for the 800-candidate list. The searchable panel is a subset of those files. Pilot 1 Clarification 1 (§10, recorded before any Pilot 1 search) gives the detail. In brief:
- **Panel:** 710 unique keys from 231 files.
- **Fallbacks:** 23 keys in 20 files fall back to the v1 allTactics start state.
- **Evidence:** all 78 complete historical B2 evaluations on this panel (swart, same harness) produced the same 710 rows and the same 23 fallbacks. The fallback is deterministic and does not depend on the model. Both arms of any paired comparison therefore get identical start states.
- **Consistency:** your partial count (71 files: 208 candidate keys, 181 eligible, 4 fallbacks) fits this.

**Recommended R1 rule.** Same as Pilot 1, so the two stay comparable:
- **Primary:** all 710 rows.
- **Coverage check:** the 710 keys, and the fallback set, must equal the private lists exactly:
  - `/home/c/spongn/lvr_share/pilot1/panel_searchable_710.json` (sha256 `2b2e12a96418cd8d4243bbc636aa7f2ecefa365587503565fd113123426ef876`);
  - `panel_prefix_fallbacks.json` (sha256 `b43baf72dbb79fdbaebec61db07000d8414de973f989ea3d806883a2b853e591`).
  - Both are listed in SHA256SUMS there.
- **What still blocks:** any extra fallback, or any missing, duplicate or extra row.
- **Sensitivity line:** the 687 prefix-state rows.
- **Bootstrap:** file-cluster over 231 files, not 245.

The R1 spec's "245 files" assertion should become "710 keys, 231 files, fallback set equal to the reference". This changes the counting only, not the design. If the director agrees, it can be recorded as an R1 amendment before profiling.

**Discarded preflight attempt.** The REPL reuse caused the out-of-memory failure. The corrected fresh-process-per-file check is the right fix, and charging both attempts to R1 is correct.
