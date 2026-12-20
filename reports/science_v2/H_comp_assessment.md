# Assessment: compositional generalization from verified procedures (H-comp)

Drafted 2026-12-20 ~21:45 CET, in response to the owner's note about Goedel-Prover-V3. **Status: research assessment
and design sketch.** Nothing is scheduled. It does not interrupt C0, does not duplicate Track D's data engineering
and does not use compute beyond existing authorizations. Any experiment here needs its own review, like C1.

## 1. The hypothesis, made testable

> **H-comp.** Recurrent (weight-tied, variable-depth) models trained on verified intermediate procedures or short
> mathematical strategies generalize to *unfamiliar compositions* of those procedures more efficiently than dense
> Transformers trained on the same supervision, at matched compute.

It has two separable factors, and both need a control:

| factor | levels |
|---|---|
| **architecture** | D (dense, depth-matched D8 and parameter-matched D4) vs R (shared core, r̄ = 3, test-time r sweep), as in C0 |
| **supervision** | (s0) flat primitive traces only; (s1) the same traces with verified procedure structure (subgoal / helper-lemma statements plus boundaries) |

"More efficiently" has to be fixed in advance. Proposal: the primary outcome is verified success on held-out
compositions as a function of composition depth k (k = 1 seen, k ≥ 2 unseen combinations), at matched training FLOPs
(profiler; R counted in block applications) and matched inference budget. Secondary outcome: examples or FLOPs needed
to reach a fixed success level on k = 2. The claim is the **interaction**: R × s1 gains more on unseen k than
D × s1 does. "R is better" alone would be the C0/C1 question again, and "s1 is better" alone would be B2's.

## 2. How it connects to what we already know

| earlier result | bearing on H-comp |
|---|---|
| **Original LVR / v2-C** (audit row 5) | A discrete local rewrite loop was exact at 2.5× length, and locality mattered. That is composition *by repetition of one procedure*, which is the favourable case for recurrence. The tape, halting and band were hand-coded, so it is no credit to learning. |
| **v2-C2** (row 6) | 750× fewer traces sufficed; verified self-training substitutes for traces at intermediate budgets but **reinforces unfaithful procedures when the start is weak**. This is a direct risk for s1 built from self-generated procedures. |
| **v2-D1 pancake** (row 7) | Recurrence did not help decisions; extra test-time loops hurt. The task bound error compounding, not per-step reasoning depth. H-comp must use a domain where **per-step procedure application** needs depth, or it will reproduce D1. |
| **D2b** | EI cut demonstrations ~8× but did not extend beyond the training distance (H7b FAIL). Exploratory: self-generated proofs generalized better than imitation to *unseen word lengths* (W 79.1 vs 45.9), plausibly because varied move choices de-couple the target from absolute position. This is the closest thing we have to evidence on composition, and it is about supervision, not architecture. |
| **D2c** (row 10) | Local communication gave size generalization; scaling a global model 2M→5M *hurt* it. The architecture's inductive bias matters more than size for out-of-distribution composition there. |
| **P2** | On Mathlib, EI's gain was mostly *when to call automation* (grind as first tactic 26→58). That is a learned macro choice, i.e. a procedure-level decision, but over a hand-written procedure. |
| **Micro-strategy proposal / H3** | Blocked because Mathlib tactic traces are short (median 2, p90 5 tactics) and AC is short-horizon. **Untested, not disproven.** H-comp inherits this: at tactic level our Mathlib data has almost no compositions to hold out. |
| **B2 arms** (C_design §1) | Continued imitation (control), multi-positive, verified EI and auxiliary heads. H-comp's s1 would be a fifth objective: procedure-structured supervision. B2 must run first on the C0 winner so the supervision effect is known without the composition split. |
| **C0** (running) | So far R ties or beats D8 in dev NLL at matched training FLOPs with half the unique parameters (s1/s2 means 0.603 vs 0.605). Gate (iii), R's test-time elasticity, is the key input: **if success does not rise with test r on Mathlib, the "compose by iterating" mechanism has no support in the natural setting**, and H-comp should be run on the synthetic tier only. |

## 3. What Goedel-Prover-V3 adds (as reported; not reproduced)

From the project page and dataset card:
- Goedel-Prover-V3 is a 27B student (Qwen3.8-27B base), trained by two SFT rounds on about 5k proved agentic
  trajectories, ~1B tokens in total. The teacher is DeepSeek-V4.1-Flash.
- "Adaptive" means each round keeps only the tasks the current student does not reliably solve (≤ 6/8 attempts),
  with up to 4 teacher proofs per task.
- No student RL stage is described.
- Reported: PutnamBench 665/672 @ 4, FATE-X 59/100 @ 1.

Relevant to Science, not to Track D's data work:
1. **A natural source of procedures.** In the "synthetic" task family, other theorems and lemmas are removed, so the
   agent states and proves its own helper lemmas. The trajectories therefore contain verified
   (helper statement, proof) decompositions. That is the s1 supervision H-comp needs, produced by a teacher rather
   than mined from human tactic traces (which are short).
2. **A strong data point for "SFT on verified teacher trajectories, with a solve-rate curriculum, is enough"**.
   This lines up with D2b (verified supervision is data-efficient) and Codex E11/E13 (the action-length control tied
   or beat verified oversampling). It does not speak to architecture. It is a 27B model on ~240k-token
   trajectories; our 5M char model cannot consume these trajectories directly.
3. **The adaptive filter is a cheap, transferable control.** "Train only on what the student does not yet solve" can
   be added to B2's EI arm at our scale without new data. Worth listing as a B2 variant, not as a new study.

What it does **not** show: whether helper-lemma supervision transfers to *new combinations* of lemmas, or whether any
architecture does this better. Their gains come with the teacher's coverage, and the benchmarks do not separate
compositional novelty from in-distribution difficulty.

## 4. Proposed design (two tiers; not scheduled)

**Tier 1, synthetic (cheap and decisive for the mechanism).** We need a domain where:
- procedures are verified and reusable;
- compositions can be held out cleanly;
- per-step application needs depth (unlike pancake, D1).

Candidate: extend the v2-D braid/AC rewriting environment (verifier, P/W heads, D2b infrastructure) with a
**procedure library**: K named macro-rewrites, each a verified sequence of primitive moves.
- **Train:** all K procedures alone (k = 1), plus a subset of ordered pairs.
- **Test:** unseen pairs, triples and longer chains (k = 2–6), and pairs whose components appear only in other
  pairs.
- **Arms:** 2 architectures (D at matched FLOPs and at matched parameters; R with a test-time r sweep) × 2
  supervisions (s0 flat; s1 with procedure boundaries and intermediate-state statements). Add a **shuffled-boundary
  control** (s1 tokens with boundaries placed at random), so "more tokens" and "structure" are not confounded.
- **Seeds:** 3 per arm.
- **Cost:** D2b runs took 150–900 s each, so ~5 arms × 3 seeds × 2 sizes ≈ 30 runs ≈ **2–4 GPU-h**.

**Tier 2, Lean (only if tier 1 shows the interaction).**
- **Procedures:** helper lemmas proved inside verified proofs. Track D's Goedel-V3 import (if they do it) or our own
  S3/EI proofs give (helper statement, proof) pairs.
- **Held-out compositions:** theorems whose proofs use ≥ 2 helper types, each seen separately in training but never
  together. This needs a clustering of helper statements, which is CPU work on Track D's data and does not duplicate
  their import.
- **Outcome:** verified success on that held-out set at matched budgets, with C0's harness and controls.
- **Cost:** C1-scale, so it needs separate approval.

**Falsification (pre-specified).**
- H-comp is **not supported** if, in tier 1, R × s1 − D × s1 on unseen k ≥ 2 is within ±3 points (90% interval
  including 0) at matched FLOPs, or if s1's gain does not exceed the shuffled-boundary control.
- It is **supported in scope** if the interaction is ≥ 5 points with the interval excluding 0 across 3 seeds, and it
  grows with k.
- A tier-1 result is labelled "synthetic". The Lean claim needs tier 2.

## 5. Recommendation

1. **Now:** nothing runs. C0 continues as authorized.
2. **After C0 (≈ 21 Dec morning):** read gate (iii).
   - If R shows test-time elasticity on Mathlib: tier 1 becomes a strong next study. It is also the first concrete
     long-horizon testbed for the parked H3 micro-strategy question.
   - If R shows no elasticity: tier 1 is still worth it as the cleanest test of the mechanism, but its prior is lower.
     B2 (with the adaptive-filter variant) comes first.
3. **Ask Track D** (handoff, not a request to build anything new): whether their Goedel-V3 import can expose
   helper-lemma boundaries (statement, proof span) per trajectory. That is all tier 2 would need from them.
4. **Compute:** tier 1 ≈ 2–4 GPU-h. I will propose it with C1 for review; it is not under the C0 authorization.

## 6. Prioritization gate (added 20 Dec ~22:30, after the external audit; research_gate.md)

1. **Mechanism.** Whether weight-tied iteration plus procedure-level supervision gives *systematic* reuse of learned
   procedures, i.e. generalization to unseen combinations rather than interpolation within seen ones.
2. **Scale relevance and reversal risks.**
   - **For:** composition of known lemmas into new proofs is the central difficulty of research-level proving, and
     agentic provers (Goedel-V3) already produce helper-lemma decompositions. A positive result would say which
     supervision format to extract from such data.
   - **Against, and the reasons it may reverse:**
     1. Large dense models may learn composition from data diversity alone. Many synthetic compositional gaps close
        with scale and diversity, so a small-model architecture effect may not survive.
     2. Our earlier synthetic wins (v2-C, D2c) relied on locality and hand-coded structure. Synthetic procedure
        libraries make composition boundaries explicit in a way Lean proofs do not.
     3. D1 showed recurrence does not help when the bottleneck is error compounding, which is a large part of
        long Lean proofs.
3. **Decision changed.**
   - A tier-1 positive with a clear interaction would justify asking Track D for helper-lemma boundaries and a
     tier-2 Lean test.
   - A tier-1 null would archive the recurrence side of H-comp. The supervision side would continue inside B2, and
     no Track D work would be requested.
   - If tier 1 cannot discriminate (both architectures at ceiling or floor), it changes nothing. That risk must be
     removed in the pilot by calibrating difficulty first.
4. **Cost and stopping.**
   - Tier 1: ≤ 4 GPU-h, 3 seeds.
   - Stop after a ≤ 0.5 GPU-h calibration if no k achieves 20–80% for D × s0 (no discriminating regime).
   - Otherwise one full run, then the pre-specified verdict in §4.

**Independent research value.**
- The part that B2 and C1 do not already cover is the **held-out-composition split**. Neither B2 (objectives on
  natural dev data) nor C1 (scaling on natural dev data) separates in-distribution difficulty from compositional
  novelty.
- If C0 shows no R advantage, H-comp's architecture factor has low prior. Its supervision factor can then be tested
  more cheaply as a B2 arm with a composition-stratified dev analysis. That uses no new compute: only a re-analysis
  of B2's searches, grouping dev theorems by whether their proofs combine tactic families seen apart.

**Limits of synthetic transfer (to state in any request):**
1. Procedure identity is given in the synthetic domain but must be inferred in Lean.
2. The synthetic verifier is exact and cheap; Lean feedback is slower and partial.
3. Small alphabets and fixed move sets favour local, recurrent inductive biases, so a win may reflect the domain's
   locality (as in D2c), not composition.
4. Effect sizes on synthetic tasks have not predicted Lean effect sizes in this programme: the v2-C successes did not
   transfer as prover gains.

**Current request: none.** H-comp is re-assessed after C0 and B2. The cheapest informative step is the zero-compute
composition-stratified analysis of B2's dev searches.
