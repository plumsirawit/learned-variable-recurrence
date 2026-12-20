# Preregistration — LVR (protocol v1)

Status: **FROZEN** 2026-12-12 00:10 CET, at the commit that adds this line (git log: "preregistration frozen"),
before the first core (non-pilot) run. After that, changes are appended under
"Amendments" with a date and reason, before the runs they affect.

## Benchmark (LVR-Synth v1), frozen 2026-12-11
- Manifest: `benchmarks/manifest.json` (data seed 20261211; per-split sha256 of tokens/labels/difficulty).
  Generation order per task: test_iid, test_ood, dev_iid, dev_ood, train. Each later split
  excludes every earlier split's canonical input hashes, and each split is internally deduplicated.
- Sizes per task: train pool 250,000; dev 2,048 IID + 2,048 OOD; locked test 4,096 IID + 4,096 OOD.
- Token layout: fixed length 80 = task token + 71 body slots (PAD) + 8 query slots. Vocabulary 48
  (PAD, QUERY, SEP, START, HOPS, TERM, 4 task tokens, alpha, beta, + - *, numbers 0..31).
  Output: 32 value classes per query slot; unused slots are masked.
- T1: random permutation on 32 vertices, canonical ordered (v, f(v)) table, START s, HOPS h.
  Train/IID h 1–8, OOD 9–16. Diagnostics: cycle length, answer == start.
- T2: N=8; alpha moves the element at position i to i+1 (mod 8); beta swaps positions 0 and 1;
  applied left to right. Lengths 1–8 / 9–16, word padded to 16. Diagnostic: greedy reduced length.
- T3: prefix expressions over F17. Exact max depth via a forced spine; side branches use a shape
  mixture fixed for all depths: 20% balanced (branch prob. 1), 20% skewed (0), 60% random (0.5).
  Depth 2–3 / 4–5 (≤ 63 nodes). Diagnostics: shape, node count, zero-valued root.
- T4: chain of h edges from the start to a terminal, with random labels. The other vertices
  form short distractor paths (2–4 vertices) that end in a terminal (0.6), a cycle within the
  path (0.15) or a merge into a uniformly chosen vertex outside the path (0.25). Nothing is
  reachable from the start except the chain. h 1–8 / 9–16.
  - *Pre-freeze adjustment (recorded before the freeze).* The first design used long
    distractor paths and biased merge targets, which allowed degree shortcuts. Picking a random
    terminal with in-degree ≥ 1 scored 45–54%. After the adjustment, both the
    max-in-degree-terminal and random-candidate heuristics sit at the candidate floor,
    15% (h=1) to 28% (h=16). This floor is a known residual shortcut level. A learned
    bag/linear shortcut baseline will be reported.
- Locked test: loading needs `LVR_OPEN_TEST=1`. This is a procedural holdout, not cryptographic
  blinding: the agent can technically read every file.

## Architectures (all counts include embeddings, E, D, heads and merger)
| ID | d | heads | FFN | blocks | params |
|---|---|---|---|---|---|
| U | 192 | 6 | 896 | E + 2 untied core + D | 1,992,352 |
| I (I-F/I-A) | 192 | 6 | 880 | E + R (2 tied blocks) + D + H | 2,006,216 |
| II | 192 | 6 | 848 | E + R1 + R2 + D + H1, H2 | 1,995,440 |
| III | 176 | 4 | 672 | E + R1(root) + R2, R3(leaves) + merge L1 + D + 3 heads | 1,987,192 |
| III-Mean | 176 | 4 | 720 | as III, symmetric mean merge | 2,009,784 |
| T | 384 | 12 | 1536 | E + 16 + D | 31,971,872 |

All blocks are pre-norm LayerNorm with bidirectional SDPA attention, GELU FFN and no dropout.
Positions are fixed sinusoidal, and initialisation is truncated normal (std 0.02, zero biases).
Heads see the masked mean of non-pad latent tokens plus the mean of the query-slot features,
through LN → Linear(2d, d/2) → GELU → Linear(d/2, K). Fixed controls keep their (inactive) heads
in the parameter count; the effective used count excludes them.

## Training (common)
AdamW (0.9, 0.95), weight decay 0.01 on ≥2-D tensors only, grad clip 1.0, BF16 autocast with
FP32 loss and FP32 optimizer state. Peak LR 3e-4, 3% warmup, then cosine to 10%, all as functions
of the *FLOP fraction* of the run budget. Effective batch 128 = 4 microbatches of 32; every
microbatch holds 8 examples per task. The data stream is deterministic and identical across runs.

- **Budget anchor:** B = logical training FLOPs of U at 6,000 updates × 128, computed analytically
  as 3 × forward = **7.703e14 FLOPs**. Every student is trained to B. Teacher: up to 12,000 updates
  (2.43e16 FLOPs), with a dev check every 500 updates and patience 5.
- **FLOP estimator:** forward MACs per block = 4Ld² + 2L·d·ffn + 2L²d at the fixed padded L=80,
  plus the readout and heads (and the merger for III); FLOPs = 2 × MACs; training = 3 × forward
  for trainable parts. Frozen-backbone stages count 1× the backbone forward plus 3× the heads.
  Gate I exact expectation counts all K applications and all K decodes. This is an analytic
  estimate; a profiler calibration sample will be added.
- **Normalised cost:** c = (core block evaluations) / maximum. Gate I: k/8; II: (k1+k2)/16;
  III: (k1+k2+k3)/16.
- **Fixed controls (I-F, II-F, III-F):** one uniformly sampled legal schedule per microbatch
  (independent per node), full task loss, for the whole budget B; checkpoint at 0.60·B.
  I-F/II-F/III-F at 1.0·B are also the equal-additional-training controls for the adaptive runs.
- **I-A:** warm start from I-F@0.6 → head-only exact expectation (0.60–0.75) → joint exact
  expectation (0.75–1.0) with λ=0.1, μ=0.2 (joint only), and γ=0.01 annealed linearly to 0
  within each stage.
- **II-A / III-A:** warm start from the fixed control @0.6 → head-only score-function policy
  gradient (0.60–0.75) → joint (0.75–1.0). Per-task EMA baseline (decay 0.95), detached
  advantage, λ=0.1, γ=0.01 annealed.
- **Inference:** argmax heads with a global additive bias −β·c(k), β ∈ {−4,−2,−1,0,1,2,4,8},
  selected on dev only. Static grids are I {1..8}; II {1,2,4,8}² ∪ {(k,k)}; III root {1,2,3,6} ×
  leaves {1,2,3,5}². Shuffled controls permute realized schedules within task (frozen seed 4242),
  plus a global shuffle. The oracle is the cheapest correct static schedule (non-deployable).
- **Matched anchors:** 4, 8 and 12 block-equivalents at the reference width d=192, plus E/D
  overhead. They are reported only when both models attain the budget on dev; no interpolation
  is presented as a measurement.
- **Statistics:** paired bootstrap over examples, stratified by task × difficulty, 2,000
  replicates, seed 12345, 95% CI. Seeds: 17 (pilot and preliminary), then 29 and 43 for confirmation.

## Resource profile (owner decision 2026-12-11; amends spec §2)
- Until Fri 11 Dec 24:00: `nice 19`, idle ionice, shared caps; CPU-only setup work.
- Sat 12–Sun 13 Dec: equal priority with other users. Spec shared caps (≤ 12 GiB VRAM,
  ≤ 8 threads, one GPU job) and `nice 15` whenever another user has an active login, a GPU
  process or a real workload. **Owner-authorized relaxation:** if nobody else has been present
  for 30 continuous minutes, use up to 75% of the machine (nice 0). The guard re-checks every 60 s,
  and running chunks yield within about 60 s when someone appears. If the guard fails, the
  shared caps apply.
- 14–31 Dec (until 18:00): approved reservation with the owner as highest-priority user. Up to
  75% of resources by default, up to 90% when useful (**owner-authorized amendment** to the spec's
  32/36 GiB VRAM reserved caps). Still one GPU job and checkpointable.
- Weekend GPU-active cap 24 h; December cap 90 h. Tracked in `reports/budget.json`.

## Phase 0 measurements used for the freeze (2026-12-12)
- **Overfit, 128 fixed examples:** U reaches 98% train EM in 400 updates. Gates I/II/III reach
  100% on T1/T3/T4 but are still at about 0% on T2 at 400 updates. Gate I with sampled depths
  reaches 100% on all tasks at every depth 1, 4 and 8 after 1,500 updates, so the pipeline is
  correct and T2 memorisation is just slower under recurrence. Fixed depth-1 Gate I (the same
  architecture as U) reached 38% on T2 at 400 updates. (`reports/overfit.json`)
- **Throughput** (L40S shared with another user's job, nice 15; `reports/throughput.json`):
  U 0.034 s/update; I-F 0.076; II-F 0.071; III-F 0.104; Gate I exact head-only 0.055, joint 0.142;
  II PG joint 0.136; III PG joint 0.238; teacher 0.119. Peak reserved VRAM ≤ 2 GiB.
  Each student run over B takes under 15 minutes, so B is **not** reduced. The teacher gets the
  full 12,000-update allowance.
- **Compute-matched updates** (B / FLOPs per update): U 6,000; I-F about 2,090; II-F about 2,220;
  III-F about 2,680. Recurrent students therefore see fewer examples, as the spec anticipates
  (§1). A data-matched comparison (768k examples) is a P1 item for finalists.

## Amendments
- A1 (2026-12-12, before any core run; resource only): the shared-profile VRAM cap is **6 GiB**,
  lower than the spec's 12 GiB, because measured peaks are ≤ 2 GiB. The GPU is used cooperatively
  alongside another user's job when free VRAM stays ≥ 12 GiB above our cap and that job's average
  utilisation is ≤ 80%; otherwise we defer for 5 minutes and re-check. Lowering a cap is allowed
  by spec §2.
  - A1b (2026-12-12 01:12): the shared cap was lowered further to **2.5 GiB** (measured peak ≤ 2 GiB),
    because another user's job grew to about 31 GB and a 6 GiB cap would breach the 12 GiB reserve.
    OOM under this cap counts as a crash: retried, and if it persists the run is deferred.
- A1c (2026-12-12 03:27, owner guidance: the 12 GiB reserve is an upper bound): the reserve drops
  to 2 GiB when other users' GPU jobs are idle (mean util ≤ 5% over 60 s). Chunks yield the GPU
  whenever device free memory drops below 1 GiB. Pilots were re-queued ahead of the remaining
  teacher chunks (`configs/queue_pilots_then_T.txt`).
- A1d (2026-12-12 03:40, owner clarification: the reserve protects other jobs from running out of
  memory; GPU compute is shared freely). The rule now: a 2 GiB device-memory growth reserve
  normally, and the full 12 GiB for 30 min after the guard sees a new login session by another
  user. Chunks check device free memory every 15 s and release the GPU if it drops 0.75 GiB below
  our settled level, or below 0.3 GiB. The orchestrator backs off 180 s after a release. This
  replaces A1c's idle-utilisation condition.
- A1e (2026-12-12 03:50, owner decision after another user's job grew gradually to ~41 GiB;
  supersedes A1b–A1d for starting chunks). All GPU work was stopped. For shared/open profiles a
  chunk may start only if (1) device free memory minus our cap (2.5 GiB) is ≥ 12 GiB, **and**
  (2) other users' total GPU memory has not grown in the last 30 min (guard history,
  tolerance 256 MiB). Running chunks release the GPU if device free memory drops 0.75 GiB below
  their settled level. The reserved profile from 14 Dec is unchanged.
- A2 (2026-12-12, before any core run): `fixed_sched` was added as an optional training
  objective for prespecified fixed-schedule controls. It is unused in the P0 configs (sampled
  schedules are primary).

## Protocol v2 direction (owner decision 2026-12-12 ~03:50)
- v1 outcome: every model (U, I/II/III fixed and adaptive, the 32M teacher at 6.5k updates) stayed
  near chance on LVR-Synth v1 (macro dev EM 4–7%). Even T1 one-hop lookup stays at chance after
  20k CPU steps, with sinusoidal or rotary positions (reports/diagnostics.md). v1 is kept and
  reported as negative evidence: at 2M parameters and this budget, no architecture learns v1.
- Decision: build an **easier LVR-Synth v2** suite with the same four task types scaled down,
  chosen by an exploratory learnability probe (`scripts/probe_v2.py`: single-task U, batch 32 ×
  6,000 updates = one task's share of the U budget). v2 gets its own frozen manifest and amendment
  before any v2 core run.
- Roles (owner): the owner is mission captain; Claude is the lead agent and may revise hypotheses,
  tasks, models and data in service of the core question. Scope-level deviations go to the owner
  (by email when away).
- Weekend CPU cap raised by the owner to 64 threads (8 parallel × 8 threads, nice 15). It drops
  back to 8 threads when other users exceed about 50% machine load.

# PROTOCOL v2: LVR-Synth v2, phase v2-A (FROZEN 2026-12-12 09:55 CET, before any v2-A run)

Rationale: v1 was unlearnable for every model (negative evidence, kept). The probes
(reports/diagnostics.md, probe_v2_table.md) located a learnable regime and showed that the
training signal (per-iteration traces) decides whether a loop learns a reusable step.

**Benchmark** `lvr/bench_v2.py`, manifest `benchmarks/manifest_v2.json` (sha256 per split), seed
20261212, 2,000 examples per task and split, balanced over difficulty, deduplicated across splits;
training data on the fly from per-run seeds, excluding every eval hash (except the small-space cell
T3 depth 1, which has only 147 expressions).
| task | params | IID | OOD | far-OOD | oracle depth k | trace |
|---|---|---|---|---|---|---|
| T1 pointer chasing | n=8 | h 1–4 | 5–8 | 9–16 | h | vertex after t hops |
| T2 permutation word | n=8 | len 1–4 | 5–8 | – | len | array after t letters |
| T3 mod-p expression | p=7 | depth 1–2 | 3 | – | 2·depth | none (answer only) |
| T4 terminal chasing | n=16, exactly 3 distractor terminals | h 1–4 | 5–8 | – | h (absorbing) | vertex after t hops |
T4 shortcut audit (scripts/shortcut_t4_v2.py): random terminal floor 25.0% at every h;
bag-of-edges MLP ≤ 30% for h ≥ 2.

**Phase v2-A: Gate I step learning at oracle depth.** Depth policy learning is deferred to v2-B.
- Models: U (untied, 1.99M, 4 blocks) and Gate I (2-block R looped k times, 2.01M), RoPE.
- Arms: `ans` (loss on the final answer only) and `trace` (Gate I: every iteration decoded and
  supervised with the solver state; U: the same trace on its first core block, where defined).
- Training: single-task, AdamW (0.9, 0.95), wd 0.01, LR 1e-3, 3% warmup then cosine, batch 128,
  6,000 updates. One difficulty per batch, the same sampling for U and I (data-matched).
  Gate I uses (2+2k)/4 of U's FLOPs per update. Compute control: U-long (15,000 updates, ans,
  seed 17, every task).
- Seeds 17, 18, 19. 14 configurations × 3 seeds + 4 U-long = 46 runs.
- Evaluation: frozen dev splits at oracle depth; per-example correctness saved; paired stratified
  bootstrap over examples (2,000 replicates, seed 12345), macro over difficulty. Test splits are
  opened once, at the end of v2-A, for the final table.
- Primary hypotheses (directional):
  - H2a (loop extrapolates with traces): I-trace beats U-ans and I-ans on dev OOD for T1 and T4
    by ≥ 10 points (95% CI excludes 0) in ≥ 2 of 3 seeds.
  - H2b (answer-only loops do not learn a reusable step): I-ans OOD within 5 points of U-ans.
  - H2c (counter-dependent steps do not extrapolate even with traces): I-trace on T2 OOD < 20%.
    Exploratory: the probes predict it.
  - Capacity contrast (H-cap): hand-constructed loops solve T1/T4 at 100%
    (reports/capacity.md).
- v2-B (after v2-A): learned depth policy (Gate I-A) with trace pretraining; Gate II/III only if
  Gate I passes H2a.

## Science v2 C0 amendment: compute cap (2026-12-20 15:08 CET)

The owner authorized raising the cumulative C0 budget from 20 to 36 GPU-h on swart, within the reservation ending
22 Dec 2026. Scope to finish: the architecture comparisons (D4, D8, R, G4), independent seeds (2), verified-proof
evaluation (pass@1, 2 S3 runs per checkpoint) and the R test-time depth sweep (r in {2, 6} vs r_bar = 3).
Existing controls are unchanged: dev-NLL selection, the same lr grid per family, paired seeds, 710 dev theorems
with harness v2, searches with the GPU alone, and the locked test and protected splits untouched. C1 stays subject to
separate review.

Execution changes, made before any search ran:
- The searches are reordered by priority: pass@1, S3 run a, R at r = 6 (gate iii), S3 run b, R at r = 2.
- A budget guard stops the chain before a search if logged C0 GPU-h + 0.7 h unlogged debug time + 1.2 h headroom
  would exceed 36.
- Searches use 32 CPU shards (swart has 128 cores; 16 on ribeiro) for every arm.
- Runs started after 03:50 use per-block torch.compile: G4 and D4 lr selection, all 3e-3 runs and seed 2. This
  is numerically equivalent up to bf16 noise (600-step benchmark: dev NLL 1.348 vs 1.355 eager).
