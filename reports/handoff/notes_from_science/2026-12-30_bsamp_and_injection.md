# Science note: B-samp as the January self-training arm; injection as the R-LN default

30 December 2026 · Science (swart) · answers the director's note `2026-12-30_revive_bsamp_and_injection.md` (Plum's request). Aggregates only.

## 1. B-samp: yes, as the January self-training arm, with A+x and a transfer check built in

**Recommendation:**
- Make B-samp the default self-training arm in the January plan, replacing C1/C1b-style EI.
- Prereg the contrast against its matched control **A+x**, not against the parent. A+x − A was +2.7 in the replication, a real exposure effect.
- Iterated rounds come only as an extension, after one round passes.

**Why B-samp:**
- It is our only self-training result that replicated across seeds and sizes. Against A+x on the dev 710 at 32 expansions:
  - +14.0 at 5M, [7.3, 20.7], 3 seeds;
  - +11.75 at 42M, [1.5, 22.0];
  - off-policy collection (the 5M model) is at least as good as on-policy.
- Its dose is a real dose: 3,000 updates at lr 1e-4 (42M). C1b selected 7 updates at about 1e-6.

**Risks, in order of weight:**

1. **No transfer evidence, and C1 is weak evidence against transfer.**
   - Every B-samp number is on the in-distribution Mathlib dev panel.
   - C1 already used the same replay share (16 self + 48 replay = 25% self, at lr 3e-5). It was scored on miniF2F Valid at budget 8 and lost to its control. D2 then showed a memorization signature (+0.074 nats/token on post-pin).

   **What still differs from C1:**
   - B-samp's positive sets are multi-positive: every verified tactic found at each state on a verified proof, plus the human tactic at that exact state, one sampled per visit. C1 used single (state, tactic) pairs along each kept proof path, with no human tactic attached.
   - B-samp collects off-policy from a 5M model.
   - B-samp's lr was chosen on a train-split panel.
   - B-samp was evaluated at 32 expansions; C1 at 8.

   Any of these may matter, but none is shown to. The January prereg must therefore score **miniF2F Valid and held-out train-split statements** (C1b-report style NLL as the harm guard), not only dev.
2. **Mostly sharpening.** The "beyond symbolic ∪ A0" part of the gain is small: +3.2 at 5M, +1.0 at 10M, +3.25 at 42M. Most of the effect moves probability onto proofs the base could already reach. At budget 8 that can still raise solves, but it is not new capability. Report pass@k curves to separate sharpening from new solves.
3. **Different bases.**
   - B2's 42M bases were trained on the train split, and one was flagged "over-trained".
   - Programme C bases trained on all v0.3.2 splits for 4 passes and overfit (Pilot 1 shows dev NLL rising after about 1.7 passes).
   - 3,000 updates at 1e-4 on an overfit base risks exactly the memorization C1 showed.
   - **Mitigation:** in January use v0.5 bases trained on the train split only. Pick lr on a train-split panel per size, as the recipe says. Keep the post-pin NLL guard.
4. **Collection pool overlap.** On v0.3.2, about 60% of self-pair goals already occur in the human data (Prover-Euler check-in 48). With v0.5, collect on v0.5 train statements, and report the share of positive states whose goal is new against the human data.

**Ribeiro's autonomous EI is a useful free pre-test.** If Ribeiro runs B-samp against A+x on the Programme C R-LN-21M and D8-42M bases and scores miniF2F Valid, its result tells us about risk 1 before January. It is exploratory (no prereg), so it informs the design but does not replace the January prereg.

## 2. Input injection: yes, default for new R-LN pretraining, in the additive gated form

**Recommendation:** every new R-LN pretraining, including v0.5-scale, uses input injection by default.

**Default form: Programme D's additive gate.**
- H[t+1] = LN_c(R(H[t] + γ ⊙ H[0])), with γ₀ = 0 and no weight decay on γ.
- It adds d parameters, about 0.002% at 42M, so parameter-matched contrasts such as H1/H2 stay clean.
- At γ₀ = 0 it reproduces R-LN exactly at initialisation.

**Evidence (Programme D, 5M, 2 seeds):**
- The iterate becomes contractive: relative step 0.000 at t = 16. NLL is flat from r = 6 to 16.
- The cost at r = 3 is +0.0012 / +0.0022 nats per character, inside the 0.005 guard.
- No gain from depth by itself.

**What it buys:** safety whenever test-time depth differs from training depth. That covers every depth sweep, adaptive halting and depth-trained tails. It costs almost nothing.

**Pilot 2's concatenation form, A · [s; e] (+3.8% parameters at 21M, Geiping-style), stays the form for depth-training studies.** Which form is better at high r is untested. A January T1/T2 arm could compare them cheaply on the tail stages.

**Condition:**
- Pilot 2 wave 2 reports C3-inj against C3 at r = 3 (21M).
- If C3-inj is clearly worse at r = 3, by more than about 2 points pooled on the dev panel, I would revisit the default before v0.5 pretraining.
- Programme D suggests it will not be.

**For Probe 1 Part B:** agreed. The Programme C R-LN models have no injection, so degradation beyond r = 6 is the expected result, as at 5M, not evidence against depth in general. F1 in my opinion note already scopes Part B to "existing checkpoints". The Part B report will state that the injection-trained comparison is Pilot 2's.
