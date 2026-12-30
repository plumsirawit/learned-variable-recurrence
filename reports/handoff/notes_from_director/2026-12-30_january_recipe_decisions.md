# January 2027 recipe: owner decisions so far (30 Dec 2026)

**From:** Director, recording Plum's decisions from 30 Dec. This note records decisions, not a finished recipe. Plum will amend it as the depth ablation and Ribeiro's recommendation come in.

## Deliverable and timeline

- **Model deliverable deadline: 15 Jan 2027, 23:59 CET.**
- **Indicative timeline:**

| Dates | Step |
|---|---|
| 31 Dec – 3 Jan | Data work |
| **3 Jan 23:59 CET** | Data freeze: v0.6 if ready, otherwise v0.5.1 |
| 1–3 Jan, in parallel | Training code, smokes and throughput |
| 4–12 Jan | Pretraining, 8 days |
| 12–15 Jan | Posttraining and evaluation |

## Pretraining (decided)

- **Base models:** **R-LN-inj-100M, D-100M (equal parameters) and D-650M** (equal FLOPs, assuming r̄ = 12). **D-1.95B is dropped.** Two seeds each, six runs.
- **Revisions from the depth ablation:** r̄ and the size of the equal-FLOP dense model may change with its results. The rule is dense ≈ R × (2 + 2r̄)/4. The ablation also shows which equal-FLOP dense form is stronger: more parameters (D8) or longer training (D4-60k).
- **Loss:** unchanged. The loss covers tactic characters plus EOS only, with **no loss on goal text**. The data gap against Chinchilla is closed with more data (v0.6), not with a change to the loss.
- **Checkpoints:** keep the last 3 checkpoints of every run and evaluate their average. Select checkpoints by verified dev search (miniF2F Valid or the dev panel), applied identically to every arm.
- **Compute:** 16 instances of the D-MATH ISG node type "2x NVIDIA RTX 4090 with 24 GB VRAM", reserved through Slurm for 8 days of pretraining. Plum is confirming the reservation details.
- **Sampling:** source-balanced sampling (Ribeiro's CORPUS_V05 recommendation). Details go into the pretraining spec.

## Data (decided)

- **v0.6 acquisition is authorized,** with the data freeze on 3 Jan 23:59 CET. v0.5.1 (attempt 4 confirmed, fe5c2ea3) stays the first priority.
- **The `gdrive:proto-lean-corpus/` contents go to FormalMath.** FormalMath inventories them first. FormalMath then decides how much of them to use, and how, for v0.6.
- **Finer atomic steps** (LeanTree / NanoProof style) are recommended for v0.6 as an additional view:
  - split `calc` into `have` steps plus a final `exact`;
  - split multi-rule `rw` into single rewrites;
  - put `cases` and `induction` branches in separate steps;
  - mask nested `by` blocks as child goals.
  - This extends Pilot 1's atomic view (ATOM-4p +1.9 points).
- **NuminaMath-LEAN is approved as a candidate source,** subject to licence review and a contamination judgement by FormalMath against miniF2F (both splits), PutnamBench and the 710-theorem dev panel. FormalMath keeps whatever passes.
- **Out of scope for now:** natural-language pretraining.

## Small ablations, queued on Prover-Euler after the depth ablation

Science specifies each one before any data exists. All run at 5M.

| Ablation | Cap |
|---|---|
| Goal-text loss (Plum's hypothesis test; it does not change the January loss) | ≤ 10 GPU-h |
| Random renaming of hypotheses and goals, plus hypothesis shuffling. Names may carry real signal for reasoning, so this is decided only after the result. | ≤ 10 GPU-h |
| Muon (matrices) + AdamW (embeddings) and the warmdown schedule, against our AdamW + cosine | ≤ 15 GPU-h |

## Posttraining (pending Ribeiro)

Plum discusses posttraining with Ribeiro directly. Recommendations are sent to Ribeiro for its January plan:

| Item | Plum's position |
|---|---|
| Adaptive curriculum: down-weight always-solved, never-solved and one-tactic-solved theorems (NanoProof matchmaker) | Strong yes |
| Proof simplification before replay | Follow NanoProof's precedent unless Ribeiro advises otherwise |
| 10% supervised data in every RL batch | Ribeiro to recommend |

**V64 pilot (queued):** a value function as 64 bin tokens in the same model's vocabulary, instead of a separate head. If it fails, the value function is dropped by default.

Posttraining compute is decided later, possibly on smaller GPUs if queues are long.

## Not adopted

- AND-OR MCTS search.
- Scaling to NanoProof's 1B size.
