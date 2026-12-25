# B2 Phase IIb: B-samp vs A+x on a data-scaled 42M base (FROZEN 2026-12-25 11:55, before any run)

## Why

- Phase II passed G3 at 42M (+11.75 [1.5, 22.0]), but under a pre-declared label: the 42M bases were over-trained.
  - The fixed C0 recipe ran 30k steps × 64, about 3.8 passes over 504,596 pairs.
  - Final dev NLL per character was 0.6238 / 0.6341, against 0.6009 / 0.6053 at 20k.
- Phase IIb removes that label. It also gives a clean 42M base, which a later on-policy B-samp study would need.

**Mechanism under test:** whether B-samp's gain over exposure-matched A+x holds on a 42M base that is not past its
held-out optimum.

## Design (everything else as Phase II, frozen)

**Base.**
- D8-42M (L 8, d 640, h 10, ffn 2816), 2 seeds; lr 6e-4, warmup 1,000, batch 64, the same data and C0 settings.
- **16,000 steps, about 2.0 passes.** The cosine schedule ends at 16k.
- The step count is fixed now. It comes from Phase II's observation that dev NLL got worse after 20k steps (about 2.5
  passes), with margin. It is not tuned further.
- Only the final checkpoint is used; there is no checkpoint selection.
- Tags b2p2b_D8w640_16k_s{1,2}.

**Fine-tunes, lr selection and evaluation:** identical to Phase II.
- A+x and B-samp, 3,000 steps, 25% share; lr {3e-5, 1e-4} chosen per arm on sel_panel2 (ties → 1e-4).
- 710 dev, 32 expansions, sample seeds 11 and 12, clock 1,800 s, uncached decoder, 20 shards.
- Tags p2b_42M_{Ax|Bsamp}_s{s}_sd{sd}.
- The memory chunking of operational note 1 applies.

## Endpoint, gate and checks

- **G3b:** with Δ = B-samp − A+x at 42M on the data-scaled base, paired, two-stage bootstrap, 90%:
  Δ > 0 **and** lower 90% bound > −2 → "scale-robust (clean base)". Otherwise "not scale-robust".
- **Base over-training flag**, reported (the safeguard of handoff 2026-12-24 §8a): final dev NLL > min over evaluated
  steps + 0.01, in either seed.
  - If flagged, G3b carries the label again. The base is not re-run.
- **Also reported:** beyond-U, solves per arm, clock cuts, final base dev NLL against Phase II's 42M and 5M bases, and
  the Phase II 42M Δ alongside.
  - Base dev NLL is diagnostic only. It is not a selection criterion.
- **Script:** scripts/b2_p2b_analyze.py, committed with this preregistration.

**Pre-declared reading:**
- If G3b passes, B-samp's 42M gain is not an artefact of over-training.
- If G3b fails while Phase II passed, the Phase II 42M result is attributed to the over-trained base and reported that
  way. The 5M result is unaffected.

## Cost and stop

| stage | ticket | GPU-h (estimate) |
|---|---|---:|
| 2 bases, concurrent, 16k steps | b2p2b-base42 | about 1.9 |
| 8 fine-tunes (42M, chunked) | b2p2b-ft | about 1.8 |
| lr selection, 8 searches | b2p2b-sel | about 0.8 |
| 8 evaluations, two per ticket | b2p2b-eval | about 12.5 |
| **total** | | **about 17**; hard stop **22** |

- B2 cumulative after Phase IIb: about 64 + 17 = about 81, within the 120 ceiling.
- **Email to the owner before start** (more than 6 GPU-h).
- The stop rules are Phase II's: a non-finite base loss → stop; a guard before each ticket against 22.

**Script:** scripts/b2_p2b_chain.sh (derived from b2_phase2_chain.sh). Sentinels: P2B_DONE / FAILED / STOPPED.
