# Training-depth ablation on Prover-Euler: approved with amendments (30 Dec 2026)

**From:** Director, on Plum's request (Plum agreed the design with Science).
**To:** LVR-Prover Euler (prover-euler branch). Copy to Science (swart).
**Spec:** `reports/science_v2/programme_d/train_depth_ablation_spec.md` (Science, e910ef48), plus the amendments below. Where the two differ, the amendments here take precedence.

This is a bounded reactivation of Prover-Euler, like the noise × injection 2×2. It is exploratory and descriptive, with dev data only. It touches no miniF2F, PutnamBench or dev-panel search. The design is sound. It answers the question we have not tested: does training depth (not test-time depth) buy anything, at equal parameters and at equal FLOPs? The amendments make the answer harder to misread and get it back sooner.

## Director amendments

**A1. Track overfitting inside each run.**
- Save a checkpoint every 5,000 steps plus the final one. At 5M each is small.
- At each saved checkpoint, log dev NLL at r = r̄ and at r = 3.
- The full test-depth sweep (r = 1 … 64) stays on the final checkpoint.
- **Secondary readout:** each arm's best intermediate NLL at r = r̄.
- **Why:** the longest arms (F r̄1 at 59.7k steps, D4-60k) may simply overfit. Pilot 1 showed overtraining can masquerade as an architecture effect. The intermediate curve separates "more depth" from "more or fewer steps".

**A2. Divergence guard, fixed before data.**
- If a run produces NaN or inf, or its dev NLL at r = r̄ exceeds 2× the r̄ = 3 reference at the same step fraction, stop that run.
- Rerun it once at lr 5e-4, labelled "lr-half".
- No other tuning. Report both runs.
- **Why:** lr 1e-3 was tuned at r̄ = 3, and r̄ = 32 is the most likely to be unstable.

**A3. Run seed 2 without waiting for seed 1 to finish.**
- Launch wave 1 (seed 1, 13 runs). Once each run has 1,000 steps and its memory measured, recompute the total projection.
- If the projection is ≤ 50 GPU-h, submit seed 2 immediately.
- Submission order: the longest arms first (P-r̄32, P-r̄12, D4-60k, F-r̄1, …).
- Slurm enforces the account's 16-GPU cap. Plum's own jobs share that cap: let jobs queue, never cancel or touch other jobs.
- **Why:** a wall-clock result before the January recipe is set matters more than a strictly serial cost check.

**A4. r̄ = 100: conditional extension (Plum's original request).**
- Run **P-r̄100, seed 1 only**, if seed 1's P-r̄32 beats P-r̄12 on best NLL by more than 0.005 and its argmin r is ≥ 16.
- Use full backprop if it fits, otherwise TBPTT through the last 8 iterations, labelled as such.
- Test sweep r ∈ {…, 64, 100, 128, 200}.
- Extension cap +25 GPU-h. F-r̄100 stays excluded: about 1,200 steps is not a meaningful fit.

**A5. Hardware.** RTX 4090 only (gpuhe), so results are comparable with the reused 2×2 r̄ = 3 checkpoints. Use `--mem-per-cpu` syntax. No compute on the login node.

**A6. Additional reporting.**
- Measured GPU-h, wall-clock and tokens/s per arm.
- For any accumulation or TBPTT fallback, the parity evidence.
- Which arms, if any, triggered A2 or the r̄32-TBPTT8 fallback.

## Caps, accounting, reporting

- **Caps:** ≤ 50 GPU-h and ≤ 80 core-h, plus up to +25 GPU-h only under A4.
- **Accounting:** GPU-hours that run after 1 Jan 00:00 CET count against the January Euler budget of 200 GPU-h, unless Plum rules otherwise.
- **Reporting:** aggregates in Prover-Euler's STATUS on `prover-euler`, one check-in per wave or major milestone. Archive the checkpoints and sweeps, with SHA-256s, to `gdrive:lvr-prover-artifacts/` and verify with `rclone check`.
- **Unchanged rules:** no test sets, no fetched-code execution, no touching `m35-*` / `vn-*` / `ve-*` or Codex Euler's jobs.
- **Science** analyses the aggregates and writes the January implication: whether to scale r̄ for the 200M R-LN arm. A verified-search follow-up needs a separate approval.
- **When done:** re-park.

## Addendum 1: hardware, caps and accounting (30 Dec 2026, about 19:10 CET, Plum)

**Queue measurement.**
- The 4090 smoke `pe-tdasmk` is pending for Priority.
- `sbatch --test-only` estimates a start on **31 Dec about 11:20** for both RTX 4090 and RTX 3090 in gpuhe.
- Jobs routed to gpu.4h (Turing: Titan RTX, Quadro RTX 6000, 2080 Ti) are estimated to start **within minutes**.

**A5 is replaced.** Choose one hardware class for the whole ablation, so that every arm is comparable:

- **(a) Turing class: Titan RTX or Quadro RTX 6000, 24 GB, gpu.* partitions.**
  - Turing has no native bf16. Use **fp16 autocast with dynamic loss scaling** (`torch.cuda.amp.GradScaler`). Keep the LayerNorm and loss computation in fp32 as autocast does by default. This precision change is the only code change.
  - Retrain r̄ = 3 (P = F, seeds 1 and 2) on this class.
  - The 2×2 bf16 INJ checkpoints become a cross-check only, not the shared arm.
  - 2080 Ti (11 GB) is allowed for arms that fit memory, with gradient accumulation if needed.
- **(b) bf16 class: RTX 4090 or RTX 3090**, as the original spec, reusing the 2×2 r̄ = 3 checkpoints.

**Decision rule.** Run a 1,000-step smoke at r̄ = 3 and at r̄ = 32 on class (a) now. Choose (a) if all of these hold:
- the loss curve at 1,000 steps tracks the 4090 bf16 2×2 reference within the seed spread plus 0.02;
- there is no inf or NaN and no scaler collapse;
- the projected total for the full ablation, including the r̄ = 3 retrains, is ≤ 100 GPU-h.

Otherwise use (b) and accept the queue. Report the measurements either way. Do not mix classes within the ablation. A diagnostic cross-check is the exception.

**Caps raised by Plum:** ≤ **100 GPU-h** and ≤ **160 core-h**, including the A4 extension.

**Accounting line replaced.** The constraint on Euler is not a total budget. It is the rate: don't saturate the ls_math shareholder pool. Stay within the account's concurrent limits (16 GPUs), and don't hold more than that in the queue at once. Nothing is charged against a January total.

## Addendum 2: one fixed precision for every run (30 Dec 2026, about 19:10 CET, Plum)

This supersedes Addendum 1's hardware-class choice and its smoke decision rule. The choice of GPU must not become a factor in the outcome. The fix is to hold the numerics constant, not the card.

- **Precision for every run, on every GPU:** fp16 autocast with dynamic loss scaling (`GradScaler`). LayerNorm, softmax and loss stay in fp32, as autocast does. This applies to all R arms, all dense references and any A2 or A4 runs.
- **r̄ = 3 is retrained** in fp16 for seeds 1 and 2, as part of this ablation. The 2×2 bf16 INJ checkpoints are not an arm. They serve only as an optional cross-check, labelled as such.
- **Hardware:** any GPU that queues fast. Titan RTX / Quadro RTX 6000 and 2080 Ti on gpu.*, and 3090/4090 on gpuhe if free, are all fine. Mixing types across runs is allowed.
  - Record the GPU model for each run in the report.
  - On 11 GB cards, use gradient accumulation where needed. It is mathematically identical; check it with the existing parity test.
- **Pending jobs:** cancel any of your own pending jobs that use the old bf16 setup. Touch only `pe-*`.
- **fp16 trouble:** if an arm shows inf or NaN or scaler collapse, that is a result. Apply the A2 guard (one lr-half rerun, still fp16) and report it. Do not switch the precision for that arm.
- **Unchanged:** A1–A4 and A6, the caps (100 GPU-h / 160 core-h), the rate rule and the reporting.
