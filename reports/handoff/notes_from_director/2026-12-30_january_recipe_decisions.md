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

## Addendum 1: pretraining compute (30 Dec 2026, Plum)

**Access.** Plum holds approved D-MATH shareholder access on Euler, share `ls_math`, sponsored by Prof. Iozzi. This is not an exclusive reservation: the share is shared with other D-MATH users. Per `my_share_info` and the ISG guide (18 June 2026), the share holds:

- **1,216 cores, 4,160 GiB RAM and 72 GPUs.**
- **28 nodes with 2× RTX 4090 (24 GB) each, 56 GPUs in total.** Each of these nodes has 16 cores and 48 GB RAM.
- **16 nodes with 1× RTX Pro 6000 Blackwell (96 GB) each.** Each has 8 cores and 96 GB.

Submit with `-A ls_math`. Slurm shows no per-user GPU limit on our associations.

**Working limit for January pretraining:** **8 nodes × 2 RTX 4090 = 16 GPUs**, for 8 days (4–12 Jan). That is about 29% of the share's 4090s. If the queue makes 16 GPUs impractical, Plum may raise the limit, at the cost of a longer queue.

- **Budget check.** 16 GPUs × 192 h ≈ 3,070 GPU-h. The six runs need about 1,060 4090-GPU-h per pass at r̄ = 12 (estimated, about 40% MFU), so about 2 passes fit with margin. Throughput is to be measured.
- **Engineering notes for Prover-Euler:**
  - Use whole-node jobs (2 GPUs, 16 cores, 48 GB) with DDP.
  - Multi-node DDP is needed only if a run must exceed one node's throughput. Measure the interconnect cost first.
  - Partition time limits require checkpoint and resume chaining. gpuhe.120h allows 5 days, and `.bulk` partitions allow longer.
  - Each GPU gets about 24 GB of host RAM, so stream data rather than loading it whole.

The RTX Pro 6000 nodes (96 GB) are an option for posttraining or for the 650M runs if the 4090 queue is long. Keep one precision per experiment.

## Addendum 2: atomic-step view is the January pretraining view (30 Dec 2026, Plum)

**Evidence.** Pilot 1 at 21M on Mathlib, dev panel of 710, two seeds (Science 59cf0e92):
- the atomic-step view (ATOM-4p) beats the all-pairs view trained identically (ALL-0.3U) by **+1.69 points in each seed** (p 0.018);
- shorter training alone adds nothing (ALL-0.3U − ALL +0.2 points, p 0.85).

**Decision (Plum).** January pretraining uses the atomic-step view. Datasets that don't yet support it gain it now:

| Release | Contents |
|---|---|
| **v0.5.2** | v0.5.1 plus an atomic-step view for every source where one can be derived. It becomes the fallback dataset if v0.6 misses the 3 Jan freeze. |
| **v0.6** | Built with the atomic-step view from the start. |

**Definition.** Use **Pilot 1's ATOM rule**, the tested definition:
- leaf tactic steps;
- container heads for `have` / `haveI` / `suffices` / `obtain … :` / `replace`, emitted at the container's goals-before;
- `·` and `classical` dropped;
- `calc` kept whole if it is ≤ 192 characters;
- other containers dropped and counted.

The reference implementation is `scripts/lp_views.py` at main `6b92524b`. Science answers any questions on the definition.

**Finer LeanTree / NanoProof splits.** These split `calc` into `have` steps, split multi-rule `rw` into single rewrites, and separate `cases` and `induction` branches. They are **untested here**, so they ship as a separate, flagged view, not the default, with replay rates reported. The January default stays the ATOM rule unless a pilot shows that the finer view is better.

Existing views are kept unchanged alongside the new ones. Every release gets an exact digest that Plum confirms before upload.

## Addendum 3: sampling caps, clipped rows, competition batch (30 Dec 2026, Plum)

Input: Ribeiro's v0.5 deep audit, `reports/ribeiro/V05_DEEP_REVIEW.md` (ribeiro-pilots da8ff8d6).

**1. Per-template sampling caps: yes.** Director recommendation, adopted:
- **Weighting:** a family's sampling weight is proportional to the square root of its total occurrences, uniform within the family.
  - "Family" means FormalMath's template or generator family ID; failing that, Ribeiro's filename group.
  - On Ribeiro's numbers this cuts the five numerical families from about 90% to about 6% of Formalpedia draws (V06_DATA).
- **Sources:** balance them explicitly. Mathlib, Formalpedia and new competition data each get a stated share, which Prover-Euler and Science set in the pretraining spec and report.
- **Text:** no deduplication or digit masking of training text.
- **Helper rows:** kept, and region-labelled so their share can be reported.

**2. Rows whose goal is clipped away: dropped by default.** A row is dropped if the model-visible state no longer contains the goal's target.
- **The aim is that v0.6 rows are not clipped away.** FormalMath stores full ordered goals and local context.
- **Default input projection: target-preserving**, as Ribeiro proposed. If the state fits the 1,200-character window, nothing changes, so every row that fits today is identical. If it doesn't fit, keep the first goal's target and fill the remaining budget from the start and end of its context.
- Drop only rows whose target alone exceeds the window.
- Prover-Euler implements it and Science sanity-checks it. Measure first on the training data, then enable it in the pretraining spec:
  - the share of rows changed;
  - collisions;
  - the share of actions whose names survive.
- The 1,200-character window itself is unchanged for January.

**3. Competition batch (Ribeiro §5): attempt it inside the v0.6 freeze.** Plum notes that agent throughput allows it.
- Scope: about 1,000 competition problems that already have verified Lean proofs, by subject as in Ribeiro's table, from approved sources (NuminaMath-LEAN, Compfiles, the Drive corpus and similar).
- Requirements: parent problem IDs, the family holdout, and a contamination screen against miniF2F and PutnamBench.
  - The screen must be especially strict, because miniF2F itself is drawn from competitions (AMC, AIME, IMO, MATH).
- FormalMath decides the achievable size by 3 Jan 23:59 and reports it.
- Autoformalizing new problems, including Plum's own competition problems, is a later step.
