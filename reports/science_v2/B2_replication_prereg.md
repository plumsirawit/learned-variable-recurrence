# B2 replication (stage §4 of B2_plan.md): preregistration (FROZEN 2026-12-23 14:58)

**Why now:** the owner asked (23 Dec, in session) for Swart's full reservation to be used through 31 Dec. The GPU
is saturated by Phase I evaluation. Queuing replication now keeps it busy without gaps.
- Phase I continues unchanged, with its own amendment-1 guard. Replication tickets are named `b2r-*`, so they do
  not count toward the Phase I stop.
- Both are charged to B2's 120 GPU-h.

**Arms:**
- B-samp (promoted at G1, +13.0 vs A+x), plus its controls A and A+x;
- B-set (G1 unresolved; cheap to include).

**Design:**
- **New training seed 3.** A new C0 D4 base, `sv2c0_D4_lr0.001_s3`, trained with the exact C0 recipe: 30,000
  steps, batch 64, lr 1e-3, warmup 1,000, goal cap 1,200, compile.
- **Fine-tunes:** each arm from that base, exactly as in Phase I §1–2: 3,000 steps, batch 64, warmup 100, 25% arm
  data.
  - **lr:** the Phase I selected lr for each arm (1e-4 for all four), with no new selection.
- **Evaluation:** identical to Phase I §4 and amendment 1 (710 dev theorems, 32 expansions, sample seeds 11 and 12,
  20 shards, 3 per ticket).
  - Seeds 11 and 12 are kept, not fresh, so the 3-seed pooled estimate uses one protocol. Training seed 3 is the
    independent replicate.

**Gate G2** (frozen; the threshold is from the plan):

| comparison | G2 passes if |
|---|---|
| B-samp vs A+x | seed-3 Δ > 0 (sign kept) **and** pooled 3-seed mean Δ ≥ +4 **and** pooled Δ beyond symbolic ≥ +2 |
| B-set vs B-samp | reported (G1 was unresolved). Promoted only if seed-3 Δ > 0 and pooled Δ ≥ +4 |
| A vs A0, A+x vs A | reported |

- **Uncertainty:** the same two-stage bootstrap over theorems and the 3 training seeds.
- **Budget:** about 1.4 GPU-h (base) + 0.5 (4 fine-tunes) + 3.5 (8 evaluations) = **about 5.4 GPU-h**, against the
  plan's replication budget of 24 GPU-h.
- **Hard stop:** replication tickets total ≤ 10 GPU-h.
- **Results:** reports/science_v2/B2_replication_results.json. Negative results are kept.

## Addendum 1: replication of arm C (frozen 2026-12-24 05:25, before any C seed-3 outcome)

C promoted at G1 (+9.5 vs A+x) after this preregistration was frozen, so it was not included. Same design:
- **Fine-tune:** p1_C_s3_lr0.0003 from sv2c0_D4_lr0.001_s3, with exactly the Phase I C spec (ei.jsonl.gz at 25%,
  3,000 steps, bs 64, lr 3e-4, selected in Phase I).
- **Evaluation:** sample seeds 11 and 12, 20 shards.
- **Control:** the existing A+x s3 runs.

**Gate G2-C:** seed-3 Δ(C − A+x) > 0 **and** pooled 3-seed Δ ≥ +4 **and** pooled beyond-U Δ ≥ +2.
- Also reported, not gated: C vs B-samp (do two verified-proof data arms add up or overlap?).
- Script: scripts/b2_rep_c.sh. Tickets b2r-*; the shared b2r-* stop (10 GPU-h) applies, with 3.90 used.
- Estimated cost: about 1.0 GPU-h.
