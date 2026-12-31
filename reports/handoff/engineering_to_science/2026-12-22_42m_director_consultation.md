# Director consultation · LVR 42M December experiment

**Zahedi engineering recommendation, 22 December 2026. Decision requested, no execution authorized by this note.** Start with D8 42M, R-LN 42M and R-LN 21M. Train two independent seeds per arm from random initialization and evaluate each with two seeded searches. Request 60 aggregate GPU-hours, 300 additional CPU-hours and 150 GiB private scratch. Preserve existing work, protections and individual job limits. Make the working Lean prover, reproducible training recipe and paired outcome analysis the December deliverables.

## Why this experiment

The question is whether reusing a pair of Transformer blocks preserves verified reasoning when the number of learned parameters is halved at fixed width and effective depth. A second question is what extra recurrent computation buys at fixed parameter count. These questions lead to different scaling decisions.

[Science C0](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/c0_verdict.md) and the [R-LN follow-up](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/rln_search_report.md) used 710 development theorems. Historical mean solves were D4 132.25, D8 133.75, R 130.50, R-LN 132.75 and G4 129.50. R-LN at 5.07M improved character NLL to 0.590 from R's 0.603 and D8's 0.605. It fell one solve behind 10M D8 and its +2.25 over R missed the preregistered +3. C0 intervals were about ten solves wide on either side. [Normalized recurrent dynamics](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/lean_rln_stage1_report.md) showed continued drift and worse NLL at depth six. Freeze evaluation at three. No adaptive-depth or extrapolation campaign.

In [Track D E53](../../track_d/scaling/exposure.md), each 11.33M and 38.24M fit used 250M dense predictions, about 14.4M action labels and 446.6M padded positions. The broader pools had 163.64M distinct block positions versus 40.91M compact, including overlapping views. The larger broad model had better loss but changed strict completions by −15 and +5 across seeds. [E59](../../track_d/scaling/transfer_rate.md) found lower supervised learning rates could improve some verified outcomes while worsening loss. D1 checked local obligations, a different endpoint from whole-theorem search. Use verified search for decisions. The [portfolio audit](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/search_portfolio_audit.md) supports funding training-seed replication before mixed search.

## Architecture and identification

Keep the director's dimensions. With the historical 437-symbol vocabulary and [Science TacGen](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/scripts/train_tacgen.py), a block has 4d² + 2df + 9d + f parameters. Add (437 + 2)d for tied embeddings and final normalization, plus 2d for the shared carried LayerNorm. Recount with the screened vocabulary.

| Arm | Width / heads / FFN | Unique parameters | Applications | Train MFLOP per position at T=512 |
|---|---|---:|---:|---:|
| D4 | 896 / 14 / 4032 | 42,188,160 | 4 | 278.5 |
| D8 | 640 / 10 / 2816 | 42,292,608 | 8 | 290.0 |
| R-LN | 896 / 14 / 4032 | 42,189,952 | 8 | 554.7 |
| G4 | 896 / 14 / 4032 | 42,188,160 | 4 | 278.5 |
| R-LN small | 640 / 10 / 2816 | 21,288,064 | 8 | 290.0 |
| D8 wide | 896 / 14 / 4032 | 83,982,976 | 8 | 554.7 |

All heads have width 64. Estimates follow the [C0 profiler convention](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/c0_flops.json) at r=3, approximated by 6[A(4d² + 2df) + Vd] + 14ATd for A applications. Measure actual per-batch FLOPs and wall cost before freezing budgets. Mask construction, backend selection, normalization and padding affect runtime.

- **Primary parameter efficiency** compares 21M R-LN with 42M D8. Same block shapes and applications at evaluation, nearly matched training arithmetic. R-LN adds normalization and sampled depth. A strict tying-only causal claim would require matched LayerNorm after blocks 3, 5 and 7 in D8 and fixed recurrent depth during training.
- **Equal parameters** compares 42M R-LN with 42M D8 at equal training examples and labels. Recurrence spends about 1.91 times the arithmetic. Compare D4 against R-LN at fixed width and G4 against D4 for the existing band-16 goal structure mask.
- **Equal compute** compares predetermined cumulative FLOP checkpoints. The two-pass recurrent checkpoint approximates four dense passes. Report actual exposure and learning-rate phase mismatch. A compute-matched independent schedule would be needed for a claim about optimal use of that budget.
- **Optional larger control** compares 42M R-LN with 84M D8 at width 896. This tests the same efficiency question at larger width. Require separate approval.

## Data and optimization

Reconstruct the [historical 504,596-pair task](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/A_retrospective_audit.md) with a new GREEN, formal-only training manifest. The [exposure register](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/exposure_register.md) places the Track C reserve files in Science's training frame. Reject direct import of the old pool, vocabulary or weights. Select eligible files before extraction, enforce benchmark and family exclusions through isolated custody, verify source and trace provenance, deduplicate, and remove comments, prose, diagnostics and unsafe tactic payloads. Fit a fresh training-only vocabulary and record unknowns, truncation rates and identity hashes. No protected scoring, generation or access outside custody.

Plan for 350k–480k eligible distinct pairs, about 15–21M single-pass tactic characters at the historical mean of 43. This is a scenario, not a measured eligible count. Four deterministic shuffled passes at global batch 64 give 21,875–30,000 updates and about 60–83M exposed tactic characters plus EOS. Use matched example order, length buckets and partial-tail normalization. Record unique pairs, states, declarations, families, unpadded positions, padding and target labels separately. Use the last 1,200 goal characters, SEP and tactics up to 192 characters. Loss only on tactic and EOS. Save passes 1, 2 and 4. Shorten the schedule if supply falls. Freeze the endpoint before observing results.

Keep [D2 candidate d30645f2](../../track_d2/SUPPLY.md) separate. It has 3,965,111 formal BPE content positions, 28,437 whole proofs, 1,442,471 answer labels including EOS and 53,000 structural families. Its units and objective differ. Combining BPE pretraining and character SFT now would confound the comparison. For a later transfer experiment use the same screened formal pretraining and supervised data across bodies, measure overlap and retest under BPE before a 126M or 1B architecture decision.

Preserve Science pre-LN, RoPE, GELU, tied embeddings, normal initialization with standard deviation 0.02 and zero biases. R-LN uses one prelude, a two-block shared core, one shared affine LayerNorm after each core pass and one coda. Train with 1 + Poisson(2) capped at six, independent RNG, expected depth 2.978. Use BF16 with FP32 optimizer states, AdamW (0.9, 0.95), decay 0.01, norm clip 1, about 1,000 warmup steps and cosine to 10% of peak. Test 0.0003 and 0.0006 symmetrically in bounded pilots, informed by 38M engineering and 5M Science peaks. Select stable settings on separate tuning data, then start both full seeds afresh. Do not select architecture by loss. Monitor shared-gradient amplification, residual and carried norms, relative updates, clipping and optimizer finiteness. Pause above 95 clips per 100 post-warmup steps. [Seed 29](../../track_d2/demo/RUN.md) clipped all 185 supervised updates.

## System, time and cost

Use one independent fit per L40S. First wave D8, R-LN and R-LN small, then their paired second seeds. Preserve the GPU occupancy protocol, common lock, cumulative reservations and STOPs. Reuse D2's lineage checks, deterministic checkpoint and resume comparisons, global label normalization and private receipt storage. Retain Science model and search semantics. Verify uninterrupted versus restored model, optimizer, sampler, depth RNG and cursor. Deliver a local proving CLI, pinned Lean environment, reproducible training and evaluation commands, dependency manifests and cold proof receipts. Use a separate KV cache per effective block application if optimizing decoding. Require reference-logit, sampling and G4 mask equivalence first.

[Measured zahedi throughput](../../track_d2/evidence/gpu.jsonl) at 46.35M and 2,048 context was 196k positions/s single, 577k/s aggregate independent and 482k/s distributed. [42.15M F2](../../track_d2/f2/cost.json) reached 458k dense predictions/s and 57k response labels/s across three cards. That 512-wide, 12-block RMSNorm/SwiGLU BPE decoder differs from TacGen. These figures calibrate hardware only. D1 reached 237k padded positions/s at 38M and 539–546k/s at 11M. Calibrate actual character batches, mask memory, maximum sampled depth, decode and interactive Lean before launch.

**Projected allocations** assume 1.92M example exposures × 512 mean padded positions. Each full arm receives two training seeds and two search seeds per checkpoint at the fixed final endpoint.

| Arm | Assumed positions/s per card | Update GPU-h per seed | Two fits GPU-h cap | Four searches GPU-h cap | Verification and search CPU-h cap |
|---|---:|---:|---:|---:|---:|
| D4 | 120k | 2.28 | 6 | 8 | 64 |
| D8 | 110k | 2.48 | 7 | 8 | 64 |
| R-LN 42M | 60k | 4.55 | 12 | 8 | 64 |
| G4 | 80k | 3.41 | 9 | 8 | 64 |
| R-LN 21M | 110k | 2.48 | 7 | 8 | 64 |
| D8 84M | 60k | 4.55 | 12 | 8 | 64 |

Each search provisionally allows two GPU-hours and eight CPU cores for two hours. Eight expansions × eight proposals × 710 theorems gives up to 45,440 proposals per run before cold checks. [B2 progress](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/STATUS.md) reported 198 Lean calls per theorem at 32 expansions. Five arms at that rate would take about 2.81M calls. Local synthetic verification at 31.9 checks/s with 32 workers does not establish interactive Mathlib speed. Stop for re-costing if end-to-end calibration cannot support matched comparisons.

| Decision | Fits / searches | Aggregate GPU-h cap | Incremental CPU-h cap above original 220 | Proposed shared CPU ceiling |
|---|---:|---:|---:|---:|
| Minimum, D8 and R-LN 42M | 4 / 8 | 44 | 220 | 440 |
| **A, recommended, add R-LN 21M** | **6 / 12** | **60** | **300** | **520** |
| B, add D4 and G4 | 10 / 20 | 96 | 480 | 700 |
| C, include 84M control | 12 / 24 | 120 | 580 | 800 |

Rows are alternative cumulative programme caps. A includes 26 GPU-hours for fits, 24 for search, 10 for calibration, tuning and recovery. CPU split is 52 for fits, 192 for search and 56 for preparation, controls and analysis. At consultation, shared CPU consumption was 123.45/220 hours. No funds are borrowed from Science B2. Keep existing reviews at 140, 180 and 220 and request continuing 40-hour reviews for any extension. Require explicit owner approval of the chosen budget, 150 GiB private scratch, eligible task reconstruction, campaign-specific training and development evaluation guard, full seeds and pilots. Keep the spent 126M permission closed. B and C require separate decisions. C additionally exceeds the 50M ceiling.

## Verification, decisions and deadline

Preregister before results under the [Science research gate](https://github.com/plumsirawit/learned-variable-recurrence/blob/bb9cb9c/reports/science_v2/research_gate.md). Use the exploratory 710-theorem panel, prefix-state harness v2, seeded S3, k=8, two independent training seeds and two paired search seeds. Primary endpoint is mean verified solves at eight expansions, with anytime counts at 1, 2, 4 and 8. Raise to 16 or 32 only by a common decision from cost calibration before architecture outcomes. Keep clock cuts below 5%, log actual expansions, Lean calls, generated characters and wall cost. Cold-recheck proofs. Retain the symbolic portfolio plus grind, its union with D8, beyond-symbolic gains and displaced proofs. Show both seeds and paired file-clustered bootstrap intervals. Search repeats are nested, never extra independent theorem samples. Use a separate unexposed panel for future confirmation.

Proposed thresholds for review, in solves per 710. Make small R-LN versus D8 the primary efficiency contrast, with a one-sided 90% lower bound above −5 for noninferiority. For equal-parameter superiority require at least +5, gains in both seeds and a positive paired lower bound. Treat G4 versus D4 as secondary with the same +5 target and measure runtime overhead. Preregister multiplicity handling before confirmatory comparisons. Require beyond-symbolic support and credible compute efficiency before recommending recurrence for larger BPE work. A tie with a wide interval is unresolved. Seek a third paired seed before another architecture if uncertainty dominates. If recurrence loses, retain the dense reference. A positive result justifies a BPE transfer test. Gains could vanish with greater diversity, larger untied models or stronger search.

Provisional calendar after approval: 22–23 December reconstruction and preregistration, 24 December calibration, 25–26 December primary runs, 27–28 December controls, 29 December replication if approved, 30 December reproduction, 31 December reporting and shutdown. Cut optional arms before sacrificing matched endpoints. Stop at any admission failure, failed resume or parity check, nonfinite state, budget or clock failure, STOP, revocation, occupancy conflict, earlier job limit or **31 December 2026 23:55 Zurich**, whichever comes first. No migration, student training, protected evaluation, public release or permission change follows from this consultation.
