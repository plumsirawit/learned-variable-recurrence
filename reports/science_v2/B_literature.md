# Science v2 · focused literature review (scaling, objectives, recurrence, graphs)

Drafted 2026-12-19 19:33 CET. This extends `reports/lit/review.md`, which covers provers, search, repair and EI
systems. Each entry's verification status is marked:

| status | meaning |
|---|---|
| **v-abs** | abstract or search summary checked today |
| **db** | already in papers.jsonl with checked abstract |
| **known** | standard reference, not re-opened today; check before citing numbers |

## 1. Compute-optimal and data-constrained scaling

- **Kaplan et al. 2020** (arXiv:2001.08361; known): loss is a power law in N, D and C. It recommends large N at fixed C.
- **Hoffmann et al. 2022, "Chinchilla"** (arXiv:2203.15556; known): scale N and D equally, at about 20 tokens per
  parameter compute-optimally. The Kaplan-vs-Chinchilla difference came largely from schedule and tuning choices.
  This is a warning for us: *scaling conclusions depend on per-size tuning*. Our Q1 verdict A is a small instance of
  this.
- **Muennighoff et al. 2023/2025, "Scaling data-constrained LMs"** (arXiv:2305.16264, JMLR 26; v-abs):
  - Up to ~4 epochs of repetition is nearly as good as unique data.
  - Beyond that, returns decay towards zero.
  - Under data constraints, spend compute on both N and epochs (epochs slightly faster).
  - >400 runs, 10M–9B.
  - Implication: our Mathlib runs (~3.8 epochs) sit at the edge of the free zone. A 38M+ model on the same pool
    needs > 4 epochs or more data.
- **Gadre et al. 2024** (arXiv:2403.08540; known): small-scale runs predict over-trained and downstream behaviour
  when the extrapolation is fitted in a consistent regime. **Schaeffer et al. 2023** (arXiv:2304.15004; known):
  apparently discontinuous "emergence" is often an artefact of the metric. Implication: use proof success at
  *several* budgets, plus a continuous companion metric such as solve-rate per theorem or log pass@k, not one
  thresholded count.

## 2. Formal-mathematics scaling and pretraining

- **GPT-f** (db): pretraining on math web text improved the Metamath prover.
- **PACT** (arXiv:2102.06203; v-abs):
  - Human Lean proof-step data is so scarce that "performance scaling with model size is quickly disrupted"
    by overfitting.
  - Self-supervised co-training tasks mined from proof terms raise held-out success from 32% to 48%.
  - This is the closest prior statement of our data-limit concern. Its remedy (auxiliary objectives from proof
    artifacts) is a Phase B candidate.
- **Llemma** (arXiv:2310.10631; known): continued pretraining on Proof-Pile-2 (math web, code, formal) improves
  formal few-shot proving. Implication: a from-scratch ~1B prover needs a formal/informal pretraining corpus far
  larger than Mathlib tactics. The scaling study must include a pretraining arm or treat its absence as a limitation.
- **DeepSeek-Prover V1/V1.5, Goedel-V2, Kimina** (db): proof counts scale mainly with *synthetic verified data*
  (autoformalised statements + EI/RL), not with architecture.
- **Lean Hammer premise selection** (arXiv:2506.07477; v-abs): larger models raise the proof rate modestly
  (27.9 → 30.1%). Combining model sizes, or neural with symbolic selection, beats scaling alone. This matches our
  union/diversity finding (S3, R-tok pass@R).
- **No dedicated scaling-law study for neural theorem proving was found** (search today). Existing evidence is
  in-passing. **This is an open gap our programme can fill at small scale.**

## 3. Inference-compute scaling

- **Brown et al. 2024, "Large Language Monkeys"** (arXiv:2407.21787; known): coverage grows log-linearly with the
  number of samples over orders of magnitude when a verifier exists. Our union curve (86 → 114 → 130 → 164 over
  1–7 runs) is the same phenomenon.
- **Wu et al. 2024, "Inference scaling laws"** (arXiv:2408.00724; known) and **Snell et al. 2024**
  (arXiv:2408.03314; known): at a fixed end-to-end budget, smaller models with more samples or search can be
  compute-optimal. The optimal split depends on difficulty. Implication: compare architectures at **matched
  end-to-end inference FLOPs plus Lean calls**, not at a fixed k.
- **Braun 2026, EI vs GRPO at matched budget** (db): training-time cheap evaluation mis-ranks recipes. This is
  direct support for Phase B's NLL-vs-success question.

## 4. Recurrent depth (weight-tied, variable duration)

- **Universal Transformers** (Dehghani et al. 2018, arXiv:1807.03819; known), **ACT** (Graves 2016,
  arXiv:1603.08983; known), **PonderNet** (arXiv:2107.05407; known): learned halting. They work on algorithmic
  tasks but are fragile at scale.
- **Geiping et al. 2025, recurrent-depth "Huginn" 3.5B** (arXiv:2502.05171; db): test-time recurrence improves
  reasoning benchmarks when trained with random unroll depth. **Saunshi et al. 2025** (arXiv:2502.17416; db): a
  looped k-layer model ≈ a kL-layer model on reasoning, but worse on memorisation. **Ouro** (arXiv:2510.25741; db).
- **Relaxed Recursive Transformers** (arXiv:2410.20672; known) and **Mixture-of-Recursions** (arXiv:2507.10524;
  known): token-level variable recursion depth, with layer-wise LoRA to relax tying.
- **Iso-depth scaling laws for looped LMs** (Schwethelm et al., arXiv:2604.21106, NeurIPS 2026; v-abs):
  - A joint law in the recurrence count r.
  - One extra recurrence is worth φ ≈ 0.46 of the unique parameters it reuses.
  - At r = 4, a 410M looped model matches a 580M plain model but costs about as much to train as a 1B plain model.
  - So looping is **parameter-efficient but compute-inefficient** at train time, which is exactly our stage-1 and
    D2a pattern.
- **Parcae** (arXiv:2604.12946; v-abs): looping as a third compute axis. Compute-optimal training raises looping
  and data together. Test-time looping has an irreducible-loss curve.
- **Truncated BPTT for looped transformers** (arXiv:2610.26030; v-abs) and **looped-MoE / SMELT laws**
  (arXiv:2609.40316, 2609.01343; v-abs): 2-loop models nearly match compute-optimal plain models at equal compute
  with fewer unique parameters. Looped models prefer a larger depth/width ratio.
- **Implication for the design.** Recurrence should be judged on three axes:
  1. unique parameters (memory and deployment cost, where it should win);
  2. training FLOPs (where the literature predicts a loss of about (1 − φ));
  3. **test-time compute elasticity**: does running more loops at inference buy proof success? It did not in our
     continuous-state experiments, unless the model was trained with random depth.

  The recurrent arm must therefore be trained with randomised unroll depth (Geiping) or it will be unfairly
  penalised on the inference axis.

## 5. Graph-based theorem proving

- **FormulaNet** (Wang et al. 2017, arXiv:1709.09994; known) and **HOList GNN** (Paliwal et al. 2019,
  arXiv:1905.10006; v-abs): graph representations of HOL terms. The GNN proves ~50% of HOList validation and beats
  sequence models in imitation + search.
- **Graph2Tac** (Rute, Olšák, Blaauwbroek et al. 2024, arXiv:2401.02949; v-abs):
  - A GNN over Coq term graphs with an online definition-embedding task.
  - 1.5× theorems solved over the offline baseline.
  - Practical on consumer hardware.
  - Its strength is generalising to *new definitions*, which matches Mathlib's novel-premise problem.
- **Nazrin** (Aniva, Oikawa, Dill, Barrett 2026, arXiv:2602.18767; db):
  - Lean 4 atomic tactics plus a GNN over expression graphs; 1.5M (stdlib) and 11M (Mathlib) parameters.
  - 57% of a stdlib slice and 34% of a Mathlib slice at 15 s.
  - Code not released. Its action space (atomic tactics with structural arguments) and representation (Expr graph)
    change together, so comparing it with a text policy is a *native-system* comparison.
- **Ours:** stage 1 GR > TXT on AC terms (size generalisation); D2c local > global on size and global > local on depth.
- **Implication:** the graph advantage in the literature is (a) generalisation to unseen terms and definitions,
  and (b) sample efficiency at small scale. Whether it persists or widens with scale is untested anywhere we found.
  Transformers with enough data may learn structure from text.

## 6. Verified expert iteration and outcome-based learning

- **Expert iteration** (Anthony et al. 2017, arXiv:1705.08439; known); **Polu et al. 2022** (db); **HTPS** (db);
  **DeepSeek-Prover V1.5 RLPAF/GRPO** (db); **Goedel-V2** (db); **Braun 2026: EI ≈ GRPO** (db); **AlphaProof**
  (db, TTRL).
- **Ours:**
  - P2: EI helps +auto on the locked test, mostly by teaching when to call automation.
  - Stage 2 and D2b: EI needs a competent start and extends competence beyond the supervised range.
  - C2: weak models reinforce unfaithful procedures under final-answer verification. Lean step verification
    removes this.
- **Implication:** EI is the cheapest outcome-based objective and is a strong baseline. GRPO-style RL is not
  clearly better at small budgets (Braun). The architecture × objective interaction matters: a family that learns
  faster from its own verified data (higher EI slope) can overtake one with better imitation NLL.

## 7. Objective alignment: imitation NLL vs verified success

- **Evidence that they decouple:**
  - Braun 2026 (cheap training-time evaluation mis-ranks recipes).
  - Track D E5/E14: NLL improves 14–16% or 0.85%, with no proof gain.
  - Ours (Phase B pilot): EI2 has worse human-dev NLL than C but the most proofs at every budget.
- **Multi-positive / set-valued supervision:**
  - Ours D2c: a set-valued loss over all optimal moves improved length generalisation.
  - Ours Q2: multi-positive InfoNCE gained on dev but not on test (retrieval).
  - Mathlib states have many valid tactics: candidate sources are found proofs, the automation portfolio, and
    S3/EI search logs.
- **Auxiliary objectives:** PACT co-training (+16 points); value or distance-to-completion heads (Braun: ~30% of
  the gain); applicability prediction (3D-Prover; our Track C offline filter: 71% of failures skipped at 95%
  recall).
- **Implication:** Phase B should measure, per objective, **verified success at several budgets** and its
  correlation with the cheap metric, not NLL alone.

## Gaps this programme can fill (small scale, defensible)

1. A **joint scaling study for a Lean prover** (N × D × inference budget) with paired seeds and verified outcomes.
   We found none.
2. **Inference-compute elasticity of recurrent and graph encoders** in theorem proving. We found none, only the LM
   loss literature.
3. **NLL-vs-success calibration across budgets and objectives** for small provers.
