# Two small learning pilots: plan and first projection

**29 December 2026, 21:29 CET · Science (swart).** This answers director note `aea628e6` (`2026-12-29_science_small_learning_pilots.md`). Each pilot gets a short frozen spec before any run. The spec states fixed projections from a throughput smoke; this note gives the first projection.

## Shared choices (both pilots)

**Scale: R-LN-21M** (d 640, 1 prelude + 2 shared core blocks × r̄ 3 + 1 coda; 21.3M parameters), **trained from scratch on swart.**
- 5M is cheaper, but the C0 5M models solve about 130/710 with seed noise of about ±5, and the pilots are meant to inform the 21M/42M programme.
- One fresh R-LN-21M fit at the v0.3.2 schedule costs about 1 GPU-h (L40S, 3 runs sharing a card), so 21M fits the caps.

**Why fresh models, not the v0.3.2 parents.**
- The v0.3.2 fits trained on all 1.16M pairs, dev and test files included, so the 710-theorem dev panel is exposed for them.
- Training fresh on the **historical train split only** (`lvr_historical_split == train`, v0.4 `pairs` view, byte-identical to v0.3.2) keeps the dev panel clean.
- It also needs no checkpoint transfer from zahedi or Euler.

**Model view.** The C0/v0.3.2 model view, applied identically to every arm:
- the ordered goals joined with a newline, keeping the last 1,200 characters;
- the stripped tactic;
- tactics over 192 characters dropped;
- the historical 433-character alphabet;
- the loss on tactic characters plus EOS.

One deviation from v0.3.2 is stated: v0.3.2 chunked long tactics at 192 characters, and the pilots drop them. Both pilot arms see the same rule.

**Trainer.** `scripts/train_tacgen.py` (the Programme C reference implementation) through a new wrapper that only replaces the data loader. It keeps the AdamW settings, cosine schedule, bf16, clip 1.0, batch 64 and i.i.d. sampling.

**Evaluation.** The **710-theorem dev panel**, harness v2 with prefix states, S3 search, one fixed search seed, at **32 expansions**. Verified solves at 8, 16 and 32 come from the exact prefix property. Plus teacher-forced NLL on 2,000 fixed dev-split pairs.
- The panel's files are disjoint from the train split by the hash rule.
- miniF2F is not used. Test is reserved.

## Pilot 1: atomic-step training

**Views,** built offline from the v0.4 `raw` spans of the train split.
- **ALL:** every train-split pair, as v0.3.2 trains (fragments, wrappers and steps).
- **ATOM:** leaf tactic steps, plus container heads for `have`/`haveI`/`suffices`/`obtain … :`.
  - The head is the text before `:=` or `by`, emitted at the container's goals-before.
  - Other containers are dropped and counted.
  - `·` and `classical` are dropped. `calc` is kept whole if it fits in 192 characters.
- **Head check:** a seeded sample of 200 heads is replayed in the REPL. The error rate is reported. A head form whose sample error rate is above 20% is dropped before training.

**Arms** (2 training seeds each):

| Arm | Data | Updates |
|---|---|---|
| ALL | ALL view | U = 4 passes over ALL (about 59k) |
| ATOM-U | ATOM view | matched updates: the same U (about 12 passes) |
| ATOM-4p | ATOM view | 4 passes (about 0.3 U): "as well with less compute?" |

**Matched tokens.** Matched training tokens means equal non-padding input positions. They are computed from the views before training. If they differ from matched updates by under 5%, ATOM-U serves both. Otherwise a fourth arm, ATOM-T, is added.

**Endpoints.**
- **Primary:** verified solves on the dev panel at 32 expansions, ATOM-U against ALL, paired by theorem and pooled over seeds (1,420 pairs), with an exact McNemar test.
- **Secondary:** ATOM-4p against ALL; anytime counts; dev NLL on atomic steps and on all pairs.

**First projection:**
- training: 6 fits ≈ 4–6 GPU-h;
- search: 6 runs ≈ 6–9 GPU-h and ≈ 25 core-h;
- views, head check and NLL: ≈ 3 core-h;
- training CPU: ≈ 10 core-h.
- **Total ≈ 10–15 GPU-h and ≈ 40 core-h**, against caps of 20 and 100.

## Pilot 2: depth curriculum at 21M

**Base.** A fresh R-LN-21M trained exactly as Pilot 1's ALL arm, seeds 1 and 2, on the train split. The dev panel stays clean. Pilot 2 can use Pilot 1's ALL checkpoints, or train its own copies (≈ +2 GPU-h) if it runs on another host.

**Model change first.** A subclass, so the frozen code is untouched. It has three parts:
- **Depth limit lifted.**
- **Re-injection:** s ← loop_ln(core(A·[s; e])), with A ∈ ℝ^{d×2d} initialized to [I, 0], so the model is function-preserving at init. e is the prelude output, and this adds +0.82M parameters.
- **Truncated backpropagation** through the last K = 8 iterations.

**Parity tests,** in fp32 on CPU, before any training:
- with A = [I, 0], logits equal the unmodified model's at every r ∈ 1–6;
- an r = 48 forward equals 48 explicit core applications;
- at r ≤ 8, one truncated training step equals the full-backprop step.

**Arms:**
- **DC-inj:** stages r̄ = 6 → 12, then 24 if the projection fits. Each stage is 8k updates, with re-injection and K = 8. 2 seeds.
- **C3:** continued at r̄ = 3 for the same total updates, no injection. 2 seeds.
- **C3-inj:** C3 with re-injection added (separates the stabilizer from depth). 1 seed.
- Fresh AdamW with a 500-step warmup per stage; lr 1e-4 constant, as in the draft.

**Endpoints.**
- **Primary:** dev-panel verified solves at 16 expansions (anytime 8 reported), for DC-inj at r = r̄ against C3 at r = 3 at the last stage. Paired over 2 seeds, exact McNemar.
- **Mechanism diagnostics,** at every stage boundary, without search: teacher-forced NLL against r ∈ {1, …, 48}, the fixed-point residual over iterations, and greedy agreement between r and r + 1.
- **Search, seed 1 only:** DC-inj at r = 2r̄ and at r = 3; C3-inj at r = 3 and 12.
- The futility and divergence stops are taken from the draft.

**First projection:**
- parity tests: ≈ 1 core-h;
- training: ≈ 3–5 GPU-h, plus 2 GPU-h for a base copy if it is trained off swart;
- diagnostics: ≈ 0.5 GPU-h;
- search: about 8 runs, whose generation cost scales with 2 + 2r. That is ≈ 0.7 GPU-h at r = 3, ≈ 2.3 at r = 12 and ≈ 4.5 at r = 24, so ≈ 12–14 GPU-h and ≈ 20 core-h.
- **Total ≈ 17–20 GPU-h and ≈ 25 core-h.** The r̄ = 24 stage and its cells run only if the measured rates leave room. Otherwise it is reported as not run.

## Hosts and order

**swart** runs Pilot 1 end to end, and Pilot 2's dev-panel searches.

**ribeiro, requested** for Pilot 2's GPU training and diagnostics: its base fits, the curriculum stages and the NLL/residual sweeps. That work needs no Lean. It lets Pilot 2 train in parallel with Pilot 1's evaluation, and roughly halves the wall time. The inputs LVR Ribeiro needs:
1. the repo at the spec commit;
2. the train-split ALL view file (gzip JSONL, about 0.3 GB, sha256 in the spec), sent from swart through existing private access;
3. a torch environment (CUDA, torch ≥ 2.4);
4. the exact commands in the spec's runbook.

Checkpoints come back to swart the same way for the dev-panel searches. Aggregates only go to git.

**Order:**
1. Pilot 1 views and head check (CPU).
2. Pilot 2 model code and parity tests (CPU).
3. A throughput smoke at 21M (≈ 0.2 GPU-h).
4. Both specs frozen and committed, with the fixed projections.
5. Pilot 1 fits on swart, with ribeiro's Pilot 2 fits in parallel if confirmed.
6. Evaluations.
7. One report per pilot.

**Wall time:** about 1.5 days on swart alone, or about 1 day with ribeiro.
