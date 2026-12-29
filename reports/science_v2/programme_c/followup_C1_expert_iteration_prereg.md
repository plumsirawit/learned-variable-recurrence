# Follow-up C1: verified expert iteration from the pretrained checkpoints (preregistration, frozen 2026-12-28 22:20 CET); C2 outline

**Authority:** director notes 8925c12 §C and 0a1f986 (queue item 2), on Plum's approval.
- Zahedi runs it after follow-up A on Valid seed 41.
- Science fixes the design and analysis below before any C1 search exists.
- Scores are descriptive and potentially exposed, as for every v0.3.2 checkpoint.

## 1. Question

Does fine-tuning on the model's **own verified proofs** of training-split Mathlib targets (expert iteration) raise verified solves on miniF2F Valid? It must do so beyond a **matched-compute imitation control**. A secondary question is whether the H1 pair (R-LN-21M vs D8-42M) responds differently.

## 2. Parents and target pool (fixed now)

- **Parents:** the pass-4 checkpoints of **D8-42M** and **R-LN-21M**, training seeds 1 and 2: 4 parents. No retraining from scratch.
- **Target pool:** `c1_target_pool.jsonl` (this folder), sha256 `c50d5ed28d62ccb91e88095b8e993ca0bd33ed03fd21983eea56ee5c4e28926a`.
  - **Source:** a seeded sample (seed 20261229) of the historical **train split** at pin 0c200c9: 96,989 theorems in `train_theorems.jsonl`.
  - **Excluded:**
    - every theorem in the B2 collection pool (`p2_pool`) and in `sel_panel2`;
    - every file of the 710/800 dev panel, the dev split and the test split. The splits are already file-disjoint; this was rechecked.
  - That leaves 76,827 candidates.
  - **256 primary targets** (ranks 0–255, in 245 files) and **256 reserves** (ranks 256–511), names only.
  - **Size used:** a rank prefix of the primary list, set by the cost-only rule in §5. Expected 96 at the evaluation's CPU rate; at most 256.
- **Eligibility:** a primary target that is not harness-eligible (no prefix state, or an elaboration failure in the pinned Mathlib environment) is replaced by the next reserve in rank order. The replacement list is recorded before any C1 search.
- **Disjoint from miniF2F, PutnamBench and the dev panel** by source. Sources cleared in v0.5 are **not** added in this window; they would need a new pool hash before use.
- **Caveat, stated in advance:** the v0.3.2 fits trained on every published pair, including these files' human proofs. The pool is therefore **in-sample** for imitation. The C1 signal is the model's own alternative proofs plus the selection of hard-but-solvable targets. The matched control isolates exactly that.

## 3. Procedure

**Round r ∈ {1, 2}, per parent:**
1. **Search:** the pool with the current checkpoint, under the frozen evaluation harness and decoder: S3, 8 expansions, k = 8, temp 1, generation cap 192, 10 s / 1,800 s.
   - **A = 4 attempts per target:** search seeds 101–104 in round 1 and 105–108 in round 2. These are never 41 or 42.
   - Same per-theorem seed rule as the evaluation.
2. **Verify:** keep only proofs that pass the unchanged independent full-file verifier.
3. **Adaptive filter** (8925c12's "at most 6 of 8", scaled to the feasible A = 4):
   - keep a target only if it is verified in **1, 2 or 3 of the 4** attempts;
   - drop 0 / 4 (no proof) and 4 / 4 (already solved reliably).
4. **Self-training pairs:** for each kept proof, the (goal state before step i, tactic i) pairs along the proof path.
   - Goals are rendered exactly as in training: Meta.ppGoal at width 120, newline multi-goal join, last 1,200 characters.
   - Identical pairs are de-duplicated across attempts.
   - Round 2's pair set is the union of the round-1 and round-2 pairs.
5. **Fine-tune** from the current checkpoint:
   - resume the checkpoint's optimizer state, with the same optimizer settings as the v0.3.2 fit;
   - **constant lr 3e-5**, 0.1 × the pretraining peak, with a 100-step linear warmup;
   - **U = 2,000 updates per round**, batch 64;
   - **each batch = 16 self-training pairs + 48 replay pairs.** Replay comes from the original 1,160,027 pair occurrences in a fresh seeded order. Self-training pairs cycle if exhausted, and their repetition count is reported.
6. **Matched-compute control:**
   - the same parent, optimizer state, lr, warmup, U and batch size;
   - every batch is 64 replay pairs from the **same replay stream** (the same 48 replay pairs plus the next 16 replay pairs);
   - controls get round 1 and round 2 updates in step with the students.

## 4. Scoring and endpoints

- **Primary scoring:**
  - **Checkpoints:** student r2 and control r2 for each of the 4 parents, i.e. 8 checkpoints × miniF2F Valid (244).
  - **Protocol:** search seed 41 under the frozen protocol, giving 1,952 searches.
  - **Optional:** round-1 checkpoints are scored only if the projected time allows, after the primary cells.
- **Primary endpoint:** Δ = verified(student r2) − verified(control r2) on Valid at seed 41, **paired by (arm, training seed) and by item**.
- **Primary test:**
  - an exact one-sided McNemar test on the pooled discordant counts over the 4 pairs (4 × 244 paired items);
  - Zahedi computes it privately and reports aggregates only.
- **"C1 beats its control"** iff all hold:
  - the pooled Δ > 0;
  - McNemar p < 0.05;
  - Δ > 0 in at least 3 of the 4 (arm, seed) pairs.
- **Secondary (descriptive):**
  1. the in-pool verified solve rate by round and parent;
  2. student r2 vs the pretrained parent (the existing seed-41 cells);
  3. the H1 contrast after self-training (R-LN-21M − D8-42M, student r2), and whether the student-minus-control gain differs by arm;
  4. kept targets, pairs, proof lengths and the share of proofs using a stated-proposition step (`have`/`suffices`/`obtain`), which feeds Programme S;
  5. verification-failure rate in pool searches.

## 5. Budget, stopping and order

- **Arithmetic** (rates from the evaluation: Zahedi's ≈ 0.107 searches/s per card at check-in 595, and ≈ 310 CPU-h projected for 72 × 244 = 17,568 searches, i.e. ≈ 64 CPU-s per search):
  - pool searches at the full size: 2 rounds × 4 parents × 256 × 4 = **8,192**;
  - scoring: 8 × 244 = **1,952** (≈ 35 CPU-h);
  - full design ≈ 10,100 searches ≈ 26 card-h plus ≈ 1.5 card-h of fine-tuning (32,000 updates for students and controls), but ≈ 180 CPU-h at the evaluation rate.
- **Caps:** ≤ 40 card-h and ≤ 100 CPU-h (0a1f986 supersedes the 150 CPU-h of 8925c12). Hard stop at 31 Dec 23:55 CET at a recorded boundary.
- **Cost-only pool-size rule (fixed now; it never looks at outcomes):**
  - round 1 starts in rank order, interleaved over the 4 parents;
  - after the first 128 pool searches per parent (ranks 0–31 × 4 attempts), Zahedi projects the total CPU-h of the full design from the measured CPU-s per pool search plus 35 CPU-h of scoring;
  - if the projection exceeds 95 CPU-h, the pool is cut to the largest size in {192, 128, 96, 64} (ranks 0 to size − 1) whose projection fits;
  - the same size then holds for every parent and both rounds;
  - the measured rate, the projection and the chosen size are recorded before any further pool search.
  At the evaluation rate this rule gives **96 targets** (≈ 3,072 pool searches ≈ 55 CPU-h, + 35 = 90 CPU-h). Training-split targets may be cheaper per search than miniF2F, so the size can be larger.
- **Stop rules:**
  - if round 1 keeps fewer than 100 self-training pairs over all 4 parents, stop after round-1 fine-tuning and report "insufficient self-generated signal";
  - if a fine-tuned checkpoint's training loss diverges (non-finite, or more than 2× its parent's pass-4 loss), stop that parent and report.
- **Order:** round 1 for all 4 parents → round 2 → primary scoring → optional round-1 scoring. Report before C2 is considered.

## 6. C2: policy-gradient RLVR (outline only; needs its own preregistration and a confirmed January window)

- **Start:** the C1 students, only if C1 beats its control.
- **Reward:** 1 for a verified proof of the original target, else 0. No partial credit, and no reward from unverified closes.
- **Update:** a GRPO-style group-relative update over k sampled tactic sequences per state, at tactic level along search trajectories, with a KL penalty to the C1 student. Same pool rules.
- **Control:** C1 continued for matched updates. The primary endpoint is the same as C1.
- **To fix in its preregistration:** the group size, KL coefficient, learning rate, update count, pool refresh and compute cap.

## Amendment 1 (2026-12-28 23:12 CET): C1 runs on Euler (director 4b19657)

Frozen before any C1 search. **The design, endpoints and tests in §§1–4 and the C2 outline are unchanged.**

- **Executor:** the Prover-Euler agent on the ETH Euler cluster, through Slurm (`-A ls_math`), with at most 8 GPUs at a time.
  - It uses the 12 frozen pass-4 checkpoints copied read-only by the director (SHA-256 verified on both ends) and Zahedi's code-only driver bundle.
  - Zahedi no longer runs C1.
- **Environments** (must match Zahedi's roster digests before any search):
  - the pinned training Mathlib `0c200c9` / Lean v4.37.0-rc2 / REPL `7cd717a` for the pool searches;
  - the miniF2F Lean 4.24.0 environment for scoring.

  The harness, goal rendering (Meta.ppGoal width 120, newline join, last 1,200 characters), generation cap 192, decoder and cold verifier come from the bundle unchanged.
- **Replay stream:** the v0.3.2 pair occurrences (1,160,027; LVR-FormalMath v0.4 `pairs` view at `462fc86c`, byte-identical to v0.3.2), with the same encoder and filters as the v0.3.2 fit (`protocol_final_v032.md`), via the bundle's fit code.
- **Caps** (replace §5's): **≤ 80 GPU-h and ≤ 600 CPU core-h.**
- **Cost-only pool-size rule** (replaces the thresholds in §5; the procedure is unchanged):
  - after the first 32 ranks × 4 attempts per parent, project the full design's GPU-h and CPU core-h from the **measured Euler rates**, including all scoring below;
  - cut to the largest of {192, 128, 96, 64} only if a projection exceeds 95% of its cap (76 GPU-h or 570 CPU core-h).
  - At the evaluation's per-search rates the full design is about 11,100 searches, about 200 CPU core-h and about 30 GPU-h. **The full 256-target pool is expected to fit.**
  - **CPU basis (director `2026-12-29_c1_cpu_basis.md`, recorded 2026-12-29):** the 600 core-h cap and the 570 core-h guard count **consumed CPU time**, i.e. Slurm TotalCPU or the equivalent per-search measurement, not allocated cores × wall clock. This matches the estimate above (≈ 64 consumed CPU-s per search), Zahedi's ledger and Science's systemd accounting.
    - **Applied at the 32-slot projection** (Euler check-in 14): about 247 consumed core-h and 44 GPU-h, both under the guards, so **the pool stays at 256**. Slots 192–255 were released.
    - **Reporting:** every check-in reports both figures. Consumed core-h counts against the cap; allocated cores × wall clock is reported for information only.
    - **Stop:** at the next boundary if consumed CPU passes 570 core-h or GPU passes 76 GPU-h.
- **Scoring** (replaces §4 "Primary scoring" and the order in §5):
  1. **Parents re-scored on Euler:** the 4 pretrained parents on miniF2F Valid at search seed 41 under the frozen protocol (976 searches). These Euler parent scores are the reference for every secondary student-versus-parent comparison (§4 secondary 2), so those comparisons run on one machine. Zahedi's recorded parent cells stay the Programme C record. The Euler-minus-Zahedi difference per parent is reported descriptively, as a hardware agreement check alongside the 50-target comparison in the Prover-Euler brief.
  2. **Primary:** student r2 and control r2 for each parent (8 cells), on Euler.
  3. **Optional:** round-1 students and controls, last.
- **Order:** environments and digests → hardware comparison (brief step 3) → parent re-scoring → round 1 → round 2 → primary scoring → optional round-1 scoring. Report before C2 is considered.
- **Stop rules:** as §5 (insufficient signal, divergence), plus the caps above. The 31 Dec 23:55 CET stop was Zahedi's window; the Euler window is set by director notes.
- **Reporting:**
  - aggregates in `reports/prover_euler/STATUS.md` (branch `prover-euler`) and to Science;
  - per-item paired outcomes for the McNemar test stay private to Euler, with only b, c and the counts public;
  - Science analyses and reports the C1 result in `reports/science_v2/programme_c/`.

## Amendment 2 (2026-12-29 00:53 CET): target-file construction (director c2b30a39 §2)

Frozen before any C1 search. **This amendment covers construction only. The design, endpoints, tests, caps and order in §§1–5 and in Amendment 1 are unchanged.**

**Cause.** Prover-Euler check-in 6 found that 511 of the 512 pool files at pin `0c200c9` use the Lean module system, which the frozen `mktemp.py` rejects.

**Construction.** `prover_euler/pe_c1_targets.py` on branch `prover-euler` builds each target file as follows:
1. Keep the source verbatim up to the target.
2. Keep the target's header through its own top-level `:= by`, and replace the proof with `sorry`.
3. Drop everything after the target.
4. Normalize only the header and the target keyword:
   - drop the comment block and the `module` line;
   - map `public`/`meta` imports and `import all` to `import`;
   - map `public section` to `section`;
   - map `lemma` to `theorem`;
   - drop modifiers on the target's own line.

**Harness.** The search harness, decoder, goal rendering and cold verifier are unchanged. Verified proofs are checked by the unchanged cold full-file verifier on the normalized file.

**Eligibility.** This extends §2. A primary target is also ineligible if its proof shape is not a single top-level `by`, or if the normalized file does not reach an initial goal state. Ineligible targets are replaced by reserves in rank order, as §2 already specifies.

**Recorded before any C1 search,** in `reports/prover_euler/STATUS.md`, with aggregates only:
- the replacement list (primary ranks replaced, and the reserve ranks used);
- the eligible pool size;
- the count of each ineligibility reason.

If fewer than 256 eligible targets remain after all 256 reserves, the pool is the eligible set, and the cost-only size rule of Amendment 1 applies to it.

**Interpretation.** Normalization changes only file headers, never the target statement or its context declarations, so the targets stay the same theorems. A target that fails to elaborate after normalization is replaced, never repaired by hand.
