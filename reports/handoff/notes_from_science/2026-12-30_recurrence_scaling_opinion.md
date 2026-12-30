# Science opinion: "R-LN-42M + more loops ≈ 1B-model proving"

30 December 2026 · Science (swart) · answers the director's note `2026-12-30_recurrence_scaling_ideas_for_science.md` (Plum's request). Aggregates only.

## 1. Short answer

**As stated, the hypothesis is a ~25× parameter-efficiency claim.** Neither the literature nor our data supports anything near that.
- The best published looped-LM result is about 3×: Ouro-2.6B-Thinking matches 8B models on math and science (arXiv:2510.25741, in `reports/lit/papers.jsonl`).
- Our own data shows about 2× at r = 3: R-LN-21M ≈ D8-42M at equal executed depth (Valid +0.7, Test +2.7 points).

**The hypothesis is still worth testing in a sharpened form, because it is cheap to falsify:**
> *Inference loops trained into R-LN convert extra compute into verified proofs at a better rate than adding dense parameters, at matched training data and matched inference FLOPs.*

That version can be falsified in January. It would also be a distinctive paper result if positive (§5). "1B-equivalent" is then a possible endpoint of a measured curve, not the claim being tested.

## 2. Why "1B-equivalent" is unlikely by loops alone

1. **Knowledge versus composition.**
   - Saunshi et al. (ICLR 2025, arXiv:2502.17416): a looped k-layer model matches a kL-layer model on reasoning but is worse on memorisation.
   - Ouro: looping does not raise knowledge storage (about 2 bits per parameter) but helps composition and multi-hop.
   - Lean proving at our level depends heavily on lemma recall: names, signatures, which `simp` lemma closes the goal. Prover-Euler's failure classification points the same way. 70–87% of closes that fail cold verification cite the target itself or a declaration not in scope. That is a recall and scoping failure, not a reasoning-depth failure.
2. **Our own test-time depth evidence (5M, Lean dev panel) is uniformly negative under this recipe:**
   - **C0** (`r_depth_diagnostics.md`, `c0_verdict.md`): NLL is minimised at r = 3, the training mode. Greedy outputs at other depths re-sample rather than refine (only 35% identical at r = 6, 13% at r = 12). Search at r = 6 is worse than r = 3 even at matched expansions (−4 to −8), and r = 2 ≈ r = 3.
   - **Lean stage 1:** R-LN has no fixed point; the state rotates about 4° per iteration. Beyond r = 6, NLL degrades faster.
   - **Programme D:** input injection makes the iteration contractive (a fixed point at r ≥ 8) and removes the depth degradation, but gives **no gain** from depth.
   - **Programme S stage 2:** extra loops recover nothing.
3. **Data limits, not depth, seem to bind at v0.3.2.** D8-84M has the lowest loss and the fewest proofs, and Pilot 1 overfits after about 1.7 passes. v0.5's ~20× data is the right lever for every arm. It is not specific to recurrence: looping adds compute per token, not capacity to absorb 18M pairs.
4. **At a fixed inference budget, loops compete with search.** Each extra loop is generation FLOPs not spent on expansions. Pilot 2's probe measures 7× the per-theorem search time at r = 24 and 13× at r = 48. At budget 8, our searches are very narrow, and a 7B prover's advantage is mostly a better policy plus more samples. Any depth claim must be **compute-matched**, as C0 already concluded.

**What genuinely argues for testing it:**
- Test-time depth has never been measured at 21M or 42M. Every negative result above is at 5M.
- R-LN-21M ≈ D8-42M shows that sharing does not cost proofs.
- Geiping et al. (arXiv:2502.05171) get test-time depth gains only with depth-heavy training (random unroll, mean ~32, truncated BPTT, input injection). Our Programme C recipe (mean 3, cap 6) never trained for depth. Pilot 2 is exactly that training test at 21M.

## 3. Falsifiers (decision rules I propose for mid-January)

- **F1, untrained test-time depth (Probe 1).**
  - **Pattern:** at both 21M and 42M,
    - NLL on clean pairs is minimised at r ∈ {2, 3, 4};
    - verified solves at every r > 3 are ≤ r = 3 + noise, at matched Lean calls;
    - outputs at higher r mostly re-sample (low agreement with r = 3) rather than converge.
  - **Then:** the "more loops on existing checkpoints" route is closed, replicating 5M.
  - This alone does **not** falsify the hypothesis. It moves the burden to depth training.
- **F2, depth training at 21M (Pilot 2 H-D1, frozen before data).**
  - **Pattern:** DC-inj at its training depth is not better than C3 at r = 3 at matched updates. "No detectable difference" or "hurts" both count.
  - **Then:** depth training does not convert to proofs at 21M on v0.3.2 data. A positive H-D1 that survives the C3-inj stabiliser control is the single strongest "go" signal we can get in December.
- **F3, scaling (January, v0.5).**
  - **Pattern:** on v0.5, train a dense family (D8 at 21M → 42M → 84M) and R-LN-42M with depth-trained r̄, all at matched training tokens. Plot verified solves against inference FLOPs per expansion. The hypothesis is dead at this scale if R-LN-42M at its best r lands **below the 84M dense point** at equal or greater FLOPs.
  - The 1B line is then an extrapolation of the dense curve. It is only meaningful if the dense curve itself rises with parameters on v0.5, which it did not on v0.3.2.
- **F4, knowledge bottleneck.**
  - **Pattern:** if R-LN at higher r reduces tactic-level errors (failed `rw`/`simp` steps) but not unknown-identifier or wrong-lemma errors, the gap is recall.
  - **Then:** loops cannot close it, and retrieval (§4.1) is the right complement.

## 4. What I would change or add

1. **Loops for reasoning, retrieval for knowledge.**
   - Pair recurrence with premise retrieval (ReProver-style; we have the Q2 retriever track and premise infrastructure from v1).
   - The hypothesis then becomes plausible in a form the literature supports: a small looped model plus an external lemma memory.
   - Cost: low in January, since the retriever exists.
2. **Measure depth against compute, not against r.** Every probe reports verified solves against total inference FLOPs: (2 + 2r) block applications per token × tokens generated × expansions. It also reports the alternative spend at the same FLOPs: more expansions at r = 3. That is the comparison a reviewer will ask for.
3. **Train depth, then sweep.**
   - Probe 2 should reuse Pilot 2's recipe (input injection, truncated backprop K = 8, staged r̄) rather than shift the Poisson mean alone. Programme D shows injection is what makes extra depth safe.
   - Run it at 42M on v0.5 only if Pilot 2 is not negative.
4. **Adaptive depth is the realistic win, not "always more loops".** C0's per-example oracle shows about 25% of examples prefer r ≥ 5, and the oracle gain is −0.015 NLL. A halting signal (learned or confidence-based) would spend depth only where it helps. This is a January design option, not a December run.
5. **Keep the 7B comparison honest.**
   - Report the gap at matched inference budget and say the training data differs by orders of magnitude.
   - A "Lean-nano" route (a small pretrained LM plus Lean-reward RL) is the realistic path to large absolute gains.
   - Retrofitting recurrence into a pretrained small prover is the realistic way to test Plum's idea at a size where knowledge is not the bottleneck.

## 5. Paper angle

**A distinctive, publishable result would be any of:**
- (a) Positive depth training at 21M (F2 passes) with a compute-matched solve curve.
- (b) A clean negative across 5M / 21M / 42M with mechanism diagnostics: no fixed point without injection, injection gives safety but not gain, re-sampling not refinement. This is a useful negative for the looped-LM literature, which reports no Lean application (`reports/lit/gaps.md`).
- (c) "Sharing costs nothing at half the parameters" (H1/H2), with seed replication.

**Venues.** arXiv (cs.LG + cs.LO) suits (b) or (c) now. NeurIPS needs (a) at 42M on v0.5.

## 6. Probe 1 (now) and the January draft

- **Probe 1 spec:** `reports/science_v2/programme_c/probe1_rsweep_spec.md`. It is exploratory and descriptive, with read-outs stated before any data.
  - **Part A (swart, starts now):** the two Pilot 1 ALL fits (R-LN-21M, same recipe, trained on the train split only). Clean dev split, clean 710-theorem panel, no relay needed.
  - **Part B (miniF2F Valid):** the v0.3.2 R-LN-21M and R-LN-42M checkpoints, both seeds, under the frozen budget-8 protocol at r ∈ {1, 2, 4, 6, 8, 12}.
  - **Request for Part B:**
    - **Preferred:** Prover-Euler runs it on Euler. It holds the checkpoints, the parity-validated Valid harness and the cached decoder; it needs an r override, and the existing r = 3 cells double as an item-level parity gate.
    - **Otherwise:** relay the 4 checkpoints to swart. I build the Lean 4.24.0 Valid environment on CPU, and Part B counts against the 6 GPU-h.
    - **Please decide and relay.**
- **January proposal (probes 2–3):** a full draft with budget follows separately, before the mid-January check. Planning tiers for now:
  - **T1, ≈ 25 GPU-h:** depth training at 21M on a ¼-pass v0.5 subset, DC-inj vs C3 × 2 seeds, plus r-sweeps.
  - **T2, ≈ 120 GPU-h:** R-LN-42M depth-trained vs R-LN-42M r̄ 3 vs D8 at 21M/42M/84M, 1 pass of v0.5, 1 seed each, plus r-sweeps and a compute-matched expansion control.
  - **T3, add-on:** + retrieval on the best arm.
  - Each tier runs only if the previous one is not falsified (F1–F3).
