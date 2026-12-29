# Item D: teacher-scaffolded lemma data pilot (preregistration)

**Frozen** at the commit that adds this file, before any item-D generation or verification.
- **Authorized by:** director note `8925c122` §D, which caps the pilot at ≤ 12 GPU-h, ≤ 30 CPU core-h and ≤ 2,000 rewrites on swart. Use is internal only, with no release.
- **Rights:** recorded first, in `RIGHTS.md` (this folder, commit `4e5ea993`). The teacher is Goedel-Prover-V2-8B, Apache-2.0, at pinned revision `dfd02e6`. The licence places no restriction on outputs.
- **Scheduling:** item D runs on swart's GPU only after Programme S stage 1 releases it (gpucoord FIFO). It never runs concurrently with a timed stage-1 job.

## 1. Question

**Can an open 8B prover rewrite existing human Mathlib proofs into scaffolded form**, with intermediate `have h : T := by …` steps that each verify? If so:
- at what yield;
- what do the lemmas look like;
- how do they compare with the two other sources of T, human stated steps and hindsight cuts (stage 0)?

This pilot is **descriptive**. It decides whether teacher scaffolds become a third supervision source in Programme S stage 3 and in M200 (gate G-D).

## 2. Material

**Sample.** 2,000 proofs from the training split (`train_theorems.jsonl`, pin `0c200c9`):
- **Excluded:** every file of the dev panel, the dev split and the test split (the splits are already file-disjoint); the C1 pool (512 names) and the C2 draft pool; and the B2 `p2_pool`.
- **Eligible proofs:** a tactic proof with ≥ 3 top-level steps (stage-0 definition), total proof text ≤ 1,500 characters, and a harness-eligible prefix state.
- **Clustering by file**, for verification cost:
  - draw files in seeded order (seed 20261230);
  - take up to 8 eligible theorems per file, in source order;
  - stop at 2,000 theorems.
- **Recorded before generation:** the theorem list, its sha256 and the file count.

**Never used:** miniF2F, PutnamBench or the dev panel. This pilot reads no benchmark material.

## 3. Generation

**Model and runtime.**
- Model: Goedel-Prover-V2-8B, re-downloaded at revision `dfd02e6`, with per-file SHA-256 checked against the hub listing. It goes into owner-only `/tmp/lvr-spongn/hf`, using an anonymous client with no personal details in requests.
- Runtime: HF `transformers`, bf16, SDPA, batch 16–32 on the L40S. vLLM is not installed and is not added for this pilot.

**Prompt.** The model card's format ("Complete the following Lean 4 code: … provide a detailed proof plan …"), adapted to a rewrite task. This is a stated deviation from the card. The prompt gives:
- the theorem statement as written in its file;
- the original human proof;
- the instruction: *"Rewrite this proof so that the main intermediate facts are stated as `have h : T := by …` steps, each with its own proof, followed by the final steps that use them. Keep the same statement. Use at least two `have` steps."*

The exact prompt text is recorded in the run directory and its sha256 in the report.

**Sampling.**
- **One sample per theorem**, so 2,000 generations in all. This is the cap.
- Temperature 0.6, top-p 0.95 (from the card's evaluation settings, to be verified in the card at run time and recorded).
- `max_new_tokens = 4096`.
- **Extraction:** the last Lean code block in the output, and from it the proof body after the statement's `:= by`.

**Throughput smoke and stop rule.**
- The first 64 theorems serve as a throughput smoke.
- If the projected GPU time for 2,000 exceeds 10 GPU-h, the run is cut to the largest multiple of 250 theorems that fits, in sampling order, and says so.
- That decision uses throughput only, never the outcomes.

## 4. Verification (the only success criterion)

**Syntactic gate.** Before Lean, a rewrite must:
- contain ≥ 2 top-level `have … : T := …` steps (or `have … : T := by` blocks);
- contain no `sorry`, `admit`, `native_decide` or new `axiom`;
- keep the statement unchanged.

Rewrites that fail the gate are counted as failures, by category.

**Full-file check.** Each file containing sampled theorems is compiled **once per check**:
- every gated rewrite is substituted into its proof span (the harness `verify` substitution), all theorems of that file at once;
- the file is compiled with `lake env lean` in the pinned environment.

A rewrite **verifies** iff there is no error and no `sorry` warning within its own span. Lean continues elaborating after an error, and statements are unchanged, so one rewrite's failure cannot change another's span.

**Calibration of the grouped check.** The grouped check is validated before use, on the 64 smoke theorems: each of them is also checked alone, and any disagreement with the grouped check is reported. The criterion is 0 disagreements; otherwise every file falls back to one compile per rewrite, within the CPU cap.

**Triviality check.** In each verified rewrite, every lemma's proof is replaced by `by first | simp | omega | linarith | norm_num | decide | ring | aesop | positivity`, and the file is compiled once more, all lemmas of a file at once. A lemma is **trivial** iff its region then compiles.

**Memory and OOM rules.**
- Each compile is a fresh `lake env lean` process.
- At most 8 compiles run in parallel, inside a `systemd-run --user` unit with `MemoryMax=96G`, with CPU accounting.
- RSS is watched during the smoke.

## 5. Measures (all descriptive, aggregates in git)

1. **Verified-rewrite yield:** verified / attempted, with a Wilson 95% interval, plus failure categories:
   - no code block;
   - statement changed;
   - fewer than 2 `have`;
   - forbidden tokens;
   - Lean error, split into unknown identifier, type mismatch and other.
2. **Lemmas:** per verified rewrite, the number of `have` steps (distribution), statement length in characters (median, p90), and the share fitting the 192-character tactic cap as `have h : T`.
3. **Triviality:** the share of lemmas closed by a single automation tactic, overall and per rewrite.
4. **Distinctness:** the share of lemma statements distinct, after normalization (stage-0 rules), from the theorem's own goal and from each other.
5. **Overlap with hindsight lemmas:** for the same theorems, the share of teacher T that exactly match (normalized) a stage-0 hindsight candidate of that proof, and the share of hindsight candidates recovered.
6. **Overlap with human stated steps:** the same, against the original proof's `have`/`suffices`/`obtain` statements.
7. **Proof-length change:** top-level steps of the rewrite against the original.
8. **Cost:** GPU-h, CPU core-h, tokens generated and throughput.

## 6. Decision rules (fixed now)

**Gate G-D: teacher scaffolds pass** iff both hold:
- the verified-rewrite yield is ≥ 30%;
- ≥ 50% of the verified lemmas are non-trivial.

If G-D passes, scaling is proposed to the director:
- at most 20k rewrites on Euler (M200 §3.3), with costs;
- the stage-2/3 comparison of three sources of T, defined in the report as the ablation {human only, human + hindsight, human + hindsight + teacher} at matched updates.

If it does not pass, the report states which threshold failed. Teacher scaffolds then stay out of stages 2 and 3 and out of M200, and the other two sources go ahead.

## 7. Budget and stops

- **Caps:** ≤ 12 GPU-h (generation, with a projected ≈ 3–6 GPU-h), **≤ 30 CPU core-h** and ≤ 2,000 rewrites.
- **Projected CPU:** ≈ 250 files × 3 compiles (rewrite check, triviality check and smoke calibration singles) × ≈ 60 core-s ≈ 12 core-h, plus extraction. The ledger is measured with systemd accounting.
- **Stop:** if the measured CPU projects beyond 30 core-h, cut whole files in sampling order.
- **Order:**
  1. sample and record;
  2. download and check the weights;
  3. smoke (64 theorems: throughput, grouped-check calibration, RSS);
  4. full generation;
  5. verification;
  6. triviality check;
  7. report.

## 8. Reporting and limits

- **Report:** `reports/science_v2/programme_s/itemD_report.md`, aggregates only.
- **Private outputs:** rewrites, per-item outcomes and prompts go to `/tmp/lvr-spongn/programme_s/itemD/`, owner-only.
- **Use:** internal only. No training happens in this pilot. Any training use needs stage-3 approval (Plum).
- **Deviations:** recorded in the report before the affected outcome is used.
- **Email to Plum:** with the report.
