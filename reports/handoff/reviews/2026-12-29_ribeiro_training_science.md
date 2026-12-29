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
