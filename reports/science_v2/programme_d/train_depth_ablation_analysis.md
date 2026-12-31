# Training-depth ablation at 5M: Science analysis and the January r̄ implication

**Science (Fred, swart), 2026-12-31 12:22 CET.**
- **Spec:** `train_depth_ablation_spec.md` (§5 readouts stated before data).
- **Data:** Eagle's check-in 62 (`origin/prover-euler`, 12:05 CET). Aggregates only.
- **Runs:** 27 of 28 (P-r̄32 s2 dropped by the cap rule); fp16 on RTX 2080 Ti; spec §6 parity exact.
- **Cost:** 91.9 of 100 GPU-h, 93.7 of 160 core-h.

## 1. The preregistered readouts (Eagle's numbers; checked against the table)

| readout | result | the deciding numbers |
|---|---|---|
| **Depth helps, iso-parameter** (P arms, same steps) | **passes, via P-r̄12** | best NLL 0.5822 / 0.5838 vs R3 0.5898 / 0.5918: −0.0076 / −0.0080, more than 10× the seed spread, argmin r = 8 in both seeds |
| Depth helps, iso-FLOP (F arms, same training FLOPs) | **fails** | every F arm with r̄ ≥ 6 is worse than R3 and than D8-30k: F6 0.608 / 0.603, F12 0.642 / 0.644, F32 0.79 / 0.83 |
| Shallow is enough | fails | P1 and P2 are 0.005–0.029 above R3 |

- **Shape:** best NLL against r̄ is U-shaped. Iso-parameter has its minimum at r̄ 12 and rises at 32. Iso-FLOP has its minimum at r̄ 2–3 and degrades steeply beyond.

## 2. What it costs to get the iso-parameter gain
- **Inference:** P-r̄12 at its argmin r = 8 needs **2.25×** the forward FLOPs of r = 3.
- **Training:** P-r̄12 took **6.7 GPU-h** against R3's 2.7–3.1, so about 2.3× the training compute for the same number of updates. Throughput was 31k against 69–80k tokens/s.
- **The gain is about 1.3% relative NLL** (0.008 nats/char).

## 3. Does an NLL gain of this size become solves? Pilot 2 already measured it
**Spec §5 says that if either "helps" rule passes, Science proposes a verified-search check at matched inference FLOPs.** I propose **not** running a separate 5M search check. Pilot 2 (finished this morning on swart) is the same test at 4× the scale, on search.
- **Pilot 2's comparison:** DC-inj (r̄ 6 → 12, an iso-parameter depth-training arm at 21M) against C3 (r̄ = 3, same updates). DC-inj's NLL at its search depth was **1–2.5% lower** than C3's, comparable to the 1.3% here.
- **Search result:** with DC-inj using **3.25×** the generation FLOPs (more than matched, in its favour), verified solves were **216 against 215 of 1,420** (Δ +0.07 points, p = 1.0, CI [−1.25, +1.39]).
- **The loss–solve disconnect appears twice in Pilot 2.** C3-inj had the best NLL of any arm and the fewest solves. At this scale, NLL differences of about 1–3% between depth variants **do not predict** verified solves.
- **Test-time depth on a shallow-trained model costs about 2 points** (Probe 1 A2, p 0.006).
- **If Dante still wants the 5M check,** it would be: P-r̄12 at r = 8 against R3 at r = 3 and against R3 given 2.25× the search budget, on swart's dev panel. That is about 3 GPU-h and 25 core-h, after F2 in January. I do not recommend it ahead of the January work.

## 4. January implication (R-LN-inj-100M; sizes are fixed by Addendum 4)
- **Keep r̄ = 3** (r ~ 1 + Poisson(2), capped at 6, as in the Programme D recipe).
- **January's constraint is fixed training compute, so the iso-FLOP readout is the relevant one.** It fails: at a fixed budget, deeper training means fewer updates, and that loss outweighs the depth gain.
- **The iso-parameter gain needs about 2.3× training and 2.25× inference compute** for an NLL improvement that, at 21M, did not become solves.
- **Do not plan test-time depth scaling** (Probe 1 A2).
- **What would change this:** a search-level gain from depth at 100M. None of the evidence so far (5M NLL, 21M search, follow-up A's "R-LN ≈ shallow dense" H3) predicts one. A depth-refinement objective (for example DC-prog, a progressive loss) is the untested idea if depth is revisited after January.
- **Cross-check with follow-up A:** the recurrent advantage that does show up (H1/H2 at 32 expansions) looks like cheap, diverse proposals under search, not depth. A shallow-dense control at matched size belongs in the January prereg.
