# Q1 protocol: is the GR-5M scaling failure optimisation or architecture? (wave 1)

Frozen 16 Dec 06:03 CET, before any Q1 run. Plan: `plan_review3.md`. Runner: `scripts/train_prover_ac2.py`
(stage-1 supervised, AC domain), identical data, evaluation and Lean checks to stage 1c.

## Background

Stage 1b/1c: at lr 3e-4, GR-5M (d320, 4.94M) had 1/3 plateau seeds, and its good seeds (n7 d4: 56–59) were below
GR-2M (mean 64, 0/3 plateaus).

## Wave 1: no code changes (`configs/prover_q1a.jsonl`, 21 runs, seeds 17/18/19, warmup 1000)

| arm | params | lr | steps | question |
|---|---|---|---|---|
| GR-5M | 4.94M | 5e-5, 1e-4, 2e-4, 5e-4 (3e-4 from stage 1c) | 30k | lr sensitivity, plateau rate per lr |
| GR-5M long | 4.94M | 3e-4 | 60k | insufficient training? |
| GR-2M long (control) | 1.95M | 3e-4 | 60k | matched-steps control |
| GR-deep (10 blocks at d192) | 4.88M | 3e-4 | 30k | depth vs width at ~5M |

## Wave 2 (needs code; frozen separately before running)

- Width-aware μP-style parametrisation, with lr tuned at 2M and transferred.
- Function-preserving expansion: a trained GR-2M grown to 5M width.

## Reported

- Per run: dev and test greedy solve per cell; plateau = dev n6 d4 solve < 50% at the end.
- Per arm: mean and per-seed values; plateau count.
- Early-training diagnostics from the logs.

## Verdict criterion (fixed in plan_review3.md)

"Optimisation, not architecture" if some recipe gives a ~5M GR ≥ GR-2M (stage 1c, lr 3e-4) on dev at n ≥ 7
in ≥ 2/3 seeds with 0/3 plateaus. The ~5M recipes are GR-5M at some lr, GR-5M long, GR-deep, or a wave-2 arm.
GR-5M long is additionally compared with GR-2M long.

## Scheduling

Q1 has the lowest priority (Q3 → Q2 → Q1). It starts after the v1 k = 32 searches finish, with at most 4
concurrent jobs, sharing the GPU with Q3 training.

# Wave 2 (frozen 16 Dec 12:47 CET, before any wave-2 run): parametrisation and function-preserving growth

Code: `train_prover_ac2.py` options `mup_base` and `grow_from`/`grow_pattern`. Queue: `configs/prover_q1b.jsonl`,
12 runs, seeds 17/18/19, lr 3e-4 (the stage-1c GR-2M lr), warmup 1000, cosine to 0.1×. Same data, evaluation and
Lean checks as wave 1.

| arm | params | recipe | question |
|---|---|---|---|
| μP-GR5M | 4.94M | d320. Adam μP-style: hidden (block) matrices get lr × 192/320; zero-init readout; logits × 192/320. Embeddings, biases, LN at base lr. Base lr transferred from 2M. | Does width-aware parametrisation remove the 5M failure? |
| μP-GR2M | 1.95M | the same parametrisation at base width (equals SP except for the zero readout and logit multiplier, both identity-scale at d192) | Base check: μP at 2M must match stage-1c GR-2M. |
| grow-GRdeep | 4.88M | stage-1c GR-2M (30k steps) grown to 10 blocks: pattern O N O N N O N O N N; new blocks zero output projections. **Verified exactly function-preserving (max |Δlogit| = 0.0).** 15k more steps. | Does a function-preserving start avoid the 5M optimisation failure? |
| cont-GR2M (control) | 1.95M | the same stage-1c GR-2M, 15k more steps at 2M | Separates "more steps" from "more capacity" for grow-GRdeep. |

**Function-preserving width expansion (Net2WiderNet)** is exact only for integer width multiples, where
LayerNorm statistics are preserved by duplicating coordinates. d192 → d384 gives about 7.7M parameters, not 5M.
It is deferred, and this is disclosed.

**Verdict:** the wave-1 criterion applies. μP-GR5M or grow-GRdeep ≥ GR-2M at n ≥ 7 in ≥ 2/3 seeds with 0/3
plateaus ⇒ "optimisation, not architecture". grow-GRdeep is also compared with cont-GR2M at matched extra steps.

**Scheduling:** starts when the Q3 searches finish (lowest priority), maxj 2, alongside wave 1.
