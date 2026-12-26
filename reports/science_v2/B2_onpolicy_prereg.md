# B2 on-policy B-samp: positives collected by the clean 42M policy (FROZEN 2026-12-26 05:56, before any run)

## Why

- B-samp beats exposure-matched A+x at every size. On the clean 42M base the gain is +10.75 [4.0, 17.0], and beyond U
  it is +5.5 [2.0, 9.5].
- But its positives were collected **once, by the 5M D4 policy**. So they are off-policy for 42M.
- **Mechanism under test:** whether positives from the 42M model's **own** search teach more than the 5M policy's
  positives, from the same theorems at the same budget.
  - One direction: positives at the model's own frontier help more.
  - The other: the 5M policy's easier positives already carry most of the signal.
- This is also the first step towards iterated, expert-iteration-style B2. It is still one round.

## Design

**Collection:**
- Clean 42M base **seed 1** (b2p2b_D8w640_16k_s1).
- The same pool, budget and seeds as the 5M main collection: train-split pool_main_{0,1,2} (12,000 theorems), S3
  k 8, **16 expansions**, max_s 600, sample seed 31, harness v2 prefix states, alternative closers.
- 3 chunks × 16 shards.
- **Difference from the 5M pool:** the 5M pool also merged the 2 G0 pilot runs (456 more theorems, sample seeds 21 and
  22). The on-policy pool has the main run only. Positive counts are reported for both.

**Extraction:** scripts/b2_extract.py, unchanged. The same symbolic directories; the positive set is
found ∪ human at the same exact state; cap 8.

**Arm B-onp:**
- The B-samp recipe exactly: 3,000 steps, 25% positive share, one positive sampled uniformly per visit.
- Starts from the clean 16k bases, **seeds 1 and 2**. Both seeds use the seed-1 policy's positives.
- So seed 2 is "same-recipe-policy" rather than strictly self-collected. This is declared, and is reported separately
  by seed.
- lr {3e-5, 1e-4} chosen on sel_panel2 (ties → 1e-4).

**Evaluation:** identical to Phase IIb (710 dev, 32 expansions, sample seeds 11 and 12, clock 1,800 s).

**Comparators reused from Phase IIb** (same bases, seeds and evaluation): B-samp (off-policy positives) and A+x.

## Endpoint and decision

- **Primary H-onp:** Δ = B-onp − B-samp, paired, two-stage bootstrap, 90%.
  - **"On-policy better"** if the lower bound > 0. Then on-policy collection becomes the B2 default recipe.
  - **"No worse"** if the lower bound > −2. Then either collection source can be used; the cheaper, earlier policy is
    preferred.
  - **"Worse"** otherwise. Then off-policy (easier) positives are better.
- **Secondary, reported:** B-onp − A+x with the G3b rule; beyond-U for both contrasts.
- **Also reported:**
  - collection yield (verified-proof theorems, positive states, multi-positive states) against the 5M collection;
  - the overlap of positive states with the 5M pos set;
  - clock cuts.
- **Script:** scripts/b2_onp_analyze.py, committed with this file. It was checked on Phase IIb data: B-samp − A+x =
  +10.75 [4.0, 17.0].

## Cost and stop

| stage | ticket | GPU-h (estimate) |
|---|---|---:|
| collection, 12,000 train theorems × 16 expansions, 42M | b2onp-collect | about 10–12 |
| extraction (CPU, about 15 CPU-s) | — | 0 |
| 4 fine-tunes | b2onp-ft | about 1.1 |
| lr selection, 4 searches | b2onp-sel | about 0.5 |
| 4 evaluations, two per ticket | b2onp-eval | about 6.2 |
| **total** | | **about 18–20**; hard stop **26** |

- B2 cumulative becomes about 81 + 20 = about 101 of the 120 ceiling.
- **Email to the owner before start** (more than 6 GPU-h).
- **Stops:**
  - collection failure → stop and report (no partial-pool extraction);
  - a guard against 26 before each ticket.

**Script:** scripts/b2_onp_chain.sh. Sentinels: ONP_DONE / FAILED / STOPPED.

## Amendment 1 (2026-12-26 12:55, before any outcome; no collected data inspected)

- **Why:** the collection rate fell to about 650 theorems per hour (5,071 of 12,000 after 7 h). That projects
  collection at about 17.7 GPU-h and a total of about 25.5, against the 26 stop. The guard before the last evaluation
  ticket could then stop the design one ticket short.
- **Change:** the hard stop rises **26 → 30 GPU-h**. B2 cumulative stays ≤ about 111 of the 120 ceiling. Nothing
  else changes.
- **Mechanics:**
  - The running chain is not edited (rule: never edit a running script).
  - If it writes ONP_STOPPED, a copy (scripts/b2_onp_chain_s30.sh, identical except stop 30) is started. It is
    idempotent: it skips every step whose outputs exist.
