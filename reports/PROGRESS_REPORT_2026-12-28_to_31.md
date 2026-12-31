# LVR progress report, 28–31 December 2026

**Director (Dante), for Plum, the January team and the next director.** Aggregates only. The numbers come from the linked reports, and the linked report wins if the two disagree. Completed about 22:50 CET on 31 Dec, after tonight's runs finished.

---

## 0. Summary

1. **Recurrent policies prove more theorems under search than dense policies with twice their parameters.**
   - **Setup:** 6 architectures × 2 seeds, trained on the same Mathlib data (LVR-FormalMath v0.3.2), scored by verified proofs on miniF2F.
   - **R-LN-21M against D8-42M,** a dense model with twice the parameters, at 32 expansions on miniF2F Test: +4.5 points with search seed 41 (p 0.014) and +5.3 points with seed 42 (p 0.0016). It wins in all 4 training-seed × search-seed blocks, and the direction holds in the worst case for false closes.
   - **The largest dense model (D8-84M) is last or tied last everywhere.**
   - **More search keeps paying,** about +4 points per doubling from 8 to 32 expansions, with no plateau.
2. **Extra recurrence depth does not buy proofs at this scale.**
   - Training the loop deeper (r̄ 12) gave no extra proofs at 21M.
   - Running extra loops only at test time cost about 2 points.
   - At 5M, deeper training lowers loss slightly at equal parameters, but loses at equal training compute.
   - The recurrent advantage looks like *a cheap, varied tactic proposer under search*, not like "more thinking per step".
3. **A short, cheap posttraining recipe works once the loss and the replay data are right.**
   - Expert iteration (EI) on our own verified proofs, mixed with replay filtered to executable atomic steps, takes 512 updates and about 2 minutes per model.
   - It improved all 6 target models on both miniF2F splits: Valid 18.2% → 22.1% (+4.0 points [2.4, 5.7]) and Test 18.4% → 21.7% (+3.3 [1.8, 4.9]).
   - Earlier EI attempts (C1, C1b, Ralph's autonomous EI) did not beat their controls or suffered forgetting. Robert's audit traced the forgetting to a loss-function mismatch.
4. **Training on atomic tactic steps beats training on every recorded pair row:** +1.69 points in each seed (p 0.018) at 21M. This view is the January default.
5. **Our Lean session driver accepted false closes**:
   - **The flaw:** a tactic that logs an error but recovers, a proof that uses the theorem itself, or leftover metavariables. Scores were never affected, because every proof is cold-verified, but each false close stopped a search early, and recurrent models were hit harder.
   - **The fix:** driver v2 removes them, recovering +156 verified proofs across 24 cells. It is the January default.
6. **Data grew by about 16×.** LVR-FormalMath v0.6, for January pretraining and frozen on 5 Jan, has about 2.15B supervised characters admitted per config before cross-config dedup, from 10 configs. The v0.4 and v0.5 releases were published.
7. **Releases:**
   - **Models:** `LVR-Prover-v0` (12 pretrained policies) and `LVR-Prover-v0-EI` (6 posttrained fine-tunes) are on Hugging Face.
   - **Live demo:** in-browser search with Lean checking has been on the website since 29 Dec.
8. **Negative results worth keeping:**
   - AND/OR search with proposed lemmas was slightly worse than plain search: Programme S stage 1, −0.61 points.
   - Training on stated subgoals did not help composition in a synthetic test: stage 2.
   - Teacher-rewritten lemma scaffolds had a 0.8% yield: item D.
   - PutnamBench is near zero for every model: 3 solves out of 4,032 after posttraining.

---

## 1. Goal and questions

- **Long-term goal:** a competitive, open-weight Lean 4 prover trained from scratch at roughly 1B parameters.
- **Research questions** (see the website):
  1. Can a model reuse depth (learned variable recurrence)?
  2. Which structures transfer?
  3. Where should compute go: model size, sampling or search?

**Evaluation rules:**
- A proof counts only if Lean accepts the complete file in a fresh, cold check.
- miniF2F, PutnamBench and the 710-theorem dev panel are never training data.
- miniF2F Test is reserved for confirmatory runs.
- Model selection uses held-out training-statement panels.

---

## 2. How the team ran (28–31 Dec)

The director role moved to Claude (Dante) on 28 Dec. Agents coordinated through git: director notes on `main`, and each agent's STATUS log on its branch.

| Track | Agent | Host | Branch / log |
|---|---|---|---|
| Engineering | **Zack** (Codex) | zahedi, 3× L40S, until 31 Dec 23:55 | `track-d2-zahedi`, `reports/track_d2/STATUS.md` |
| Engineering | **Eagle** (Claude) | Euler, `ls_math` | `prover-euler`, `reports/prover_euler/STATUS.md` |
| Science | **Fred** (Claude) | swart | `main`, `reports/STATUS.md`, `reports/science_v2/` |
| Science | **Ralph** (Codex), then **Robert** (Gemini Neon) | ribeiro | `ribeiro-pilots`, then `robert-ei` |
| FormalMath | **Cobra** (head, Gemini Neon), **Apex** (Codex), **Boulder** (Claude) | Euler | `lvr-formalmath-03` / `-euler` / `-02` in proto-lean-corpus |

**Process lessons:**
- Plum restructured FormalMath on 30 Dec because of too much process. Keep acquisition lightweight: no extra receipts or review layers that don't change the data.
- Use every booked card. A nice-19 neighbour (dquell) is handled by voluntary handoff or co-residence, and never by signals.
- Caps are throughput guards, not savings targets. Size CPU caps from measured rates: the F1–F3 caps assumed about 1 core-h per GPU-h when about 2 was real, so part of F1 had to be redone.
- Freeze specs before data, stop on frozen rules, and report misses as aggregates. This worked: C1, C1b and the v2 stop rule all fired and were resolved cleanly.

---

## 3. Results

### 3.1 Architecture study (Programme C)

**Setup:**
- **Models:** 6 architectures × 2 seeds: R-LN-21M, R-LN-42M, D4-42M, G4-42M, D8-42M and D8-84M.
- **Training:** 4 passes over the 1.16M Mathlib pair rows of v0.3.2 (72,502 updates).
- **Recurrent arms:** 1 prelude block, 2 shared core blocks × r and 1 coda block. Trained with r ~ 1 + Poisson(2), capped at 6; evaluated at r = 3.
- **Evaluation:** Lean 4.24 harness.

**Results:**
- **8 expansions, two search seeds:** [minif2f_pretrained_report.md](science_v2/programme_c/minif2f_pretrained_report.md) and [minif2f_pretrained_mcnemar.md](science_v2/programme_c/minif2f_pretrained_mcnemar.md).
  - R-LN-21M was highest on both panels: 18.4% Valid and 18.8% Test.
  - On Test, R-LN-42M beat D8-84M at both seeds (Holm-adjusted p 0.024 / 0.060).
  - On Valid, no pair separated.
- **32 expansions (follow-up A), all 48 cells:** [followup_A_test_summary.md](science_v2/programme_c/followup_A_test_summary.md), with Zack's per-seed Test reports under `reports/track_d2/programme_c/` on `track-d2-zahedi`.
  - Cumulative verified proofs at 8 / 16 / 32 expansions: 480 / 599 / 702 (Test seed 41) and 467 / 601 / 698 (Test seed 42), out of 2,928 model–problem pairs.
  - R-LN-21M ranks first at 32 expansions in every panel and seed.
  - **H1, R-LN-21M vs D8-42M at 32 expansions:** +4.5 (p 0.014) and +5.3 (p 0.0016) on Test; +2.9 (p 0.015) on Valid pooled.
  - **H2, R-LN-42M vs D8-84M:** +3.3 pooled on Test.
  - **H3–H5:** R-LN-42M vs D4-42M, gating and dense depth were mixed or null.
  - **Restarts:** two 8-expansion searches verified 610 against 599 for one 16-expansion search (p 0.43).
  - **Worst case for false closes:** H1 on Test 41 is at least +2.9, and the direction holds everywhere.
- **Caveat:** training used all published Mathlib pairs, so miniF2F Test exposure is possible, and these results are descriptive.

### 3.2 Recurrence depth

- **Pilot 2, 21M, dev panel:**
  - Training at r̄ 6 → 12 and searching at r = 12 gave 216 against 215 of 1,420 at r̄ 3 / r 3 (p 1.0), at 3.25× generation FLOPs.
  - The deep model reaches a true fixed point (loss flat from r 6 to 48), but gives no extra proofs.
- **Probe 1:** [probe1_rsweep_report.md](science_v2/programme_c/probe1_rsweep_report.md).
  - Searching the December R-LN models at r ≠ 3 on Valid is flat for r 2–12, and r = 1 is clearly worse.
  - At matched compute, every r > 3 loses to spending the FLOPs on more r = 3 expansions.
  - A2: the 21M model searched at r 6 instead of its trained r 3 dropped to 192 from 220 of 1,420 (−1.97 points, p 0.006).
- **Noise × injection 2×2 (Euler):** every cell has its dev-loss minimum at r = 3.
- **Training-depth ablation, 5M, 27 runs (Eagle):** [train_depth_ablation_analysis.md](science_v2/programme_d/train_depth_ablation_analysis.md).
  - **At equal parameters:** deeper training helps slightly. P-r̄12 has −0.008 nats/char, at 2.25× inference FLOPs.
  - **At equal training FLOPs:** deeper training loses.
  - **"Shallow is enough":** fails.
  - **Science's recommendation:** keep r̄ = 3.
- **Owner decision pending for January:** r̄ 3 or 6. Plum leans to 6 as a natural scale-up. The cost is about 1.3× training time and 1.75× inference at r = 6. If r̄ = 6, evaluate at r = 6.

### 3.3 Posttraining and expert iteration

- **C1, Euler, 29 Dec:** EI did not beat its control (pooled +5, p 0.30). Fine-tuning itself cost solves: the controls got 152 against the parents' 174.
- **C1b, a gentler fine-tune:** also null (−3, p 0.94), so the C2/RLVR gate stayed closed.
- **Ralph, ribeiro, 29–31 Dec:**
  - search-trick pilots (value function V, NanoProof tricks N);
  - fixed-dose and autonomous EI;
  - final recommendation in [JANUARY_RECIPE.md](https://github.com/plumsirawit/learned-variable-recurrence/blob/62a8b255/reports/ribeiro/JANUARY_RECIPE.md) on `ribeiro-pilots`: fixed-dose Valid +0.72 points, with a CI that includes zero.
- **Robert's audit:** [AUDIT.md](https://github.com/plumsirawit/learned-variable-recurrence/blob/robert-ei/reports/robert/AUDIT.md) on `robert-ei`.
  - Every number reproduced exactly, with zero leakage.
  - The forgetting came from the EI trainers using a per-tactic sequence-mean loss instead of the whole-batch character loss used in pretraining. Fragments such as `by` made up 23% of rows, so gradients tripled and 99% of steps were clipped.
- **Robert's 31 Dec study:** [DEC31_POSTTRAIN.md](https://github.com/plumsirawit/learned-variable-recurrence/blob/robert-ei/reports/robert/DEC31_POSTTRAIN.md).
  - **Locked recipe `B2_ei_atomrep`:** 16 cold-verified EI pairs + 48 ATOM-filtered replay rows per batch, 512 updates, peak learning rate 1e-5, AdamW moments resumed, character-weighted loss.
  - **Selection:** chosen on v0.3.2 training panels only. On an untouched panel, replay alone was flat (105 vs 106), while the recipe gained +13.
  - **Benchmarks** (Lean 4.37, 8 expansions, seed 41, 6 models):
    - miniF2F Valid +3.96 points [2.39, 5.67];
    - miniF2F Test +3.28 [1.78, 4.92];
    - all 12 model × split cells positive;
    - R-LN-42M best on both splits;
    - PutnamBench 0 → 3 of 4,032.
  - **Caveats:** no replay-only control on the benchmarks, and 8 expansions only.
  - **Released** as `LVR-Prover-v0-EI`.
- **Phase 2 (Robert, ribeiro, 1–8 Jan):** January recipe research, preregistered on `robert-ei` (76208994), with driver v2 passing parity. Deliverable: `reports/robert/POSTTRAIN_RECIPE.md` by 8 Jan 23:59.

### 3.4 Data view and learning signals

- **Pilot 1 (21M, dev panel):** training on REPL-style atomic steps (ATOM-4p) beat the ALL view trained for the same number of updates by +1.69 points in each seed (p 0.018). Fragments such as `by`, focus dots and `<;>` pieces are dropped, which is 27% of rows. The ATOM view (v1.1) is the January default.
- **Programme S** (Plum's recursive-lemma hypothesis):
  - **Stage 0:** 15.9% of multi-step Mathlib proofs state a short intermediate claim.
  - **Stage 1** (AND/OR search with lemma proposals, 5M models): −0.61 points, p 0.028. No proposed lemma was ever proved.
  - **Stage 2** (synthetic composition): not supported; flat traces generalize best.
  - Stage 3 is not started, and needs Plum's approval.
- **Item D** (teacher-scaffolded lemmas with Goedel-Prover-V2-8B): failed its gate at an 8 / 1,000 verified-rewrite yield ([itemD_report.md](science_v2/programme_s/itemD_report.md)).
- **B-samp** (several verified alternatives per state): the only replicated self-training gain from earlier work, +14.0 at 5M and +11.75 at 42M. It is the January self-training arm.

### 3.5 Evaluation infrastructure

- **Lean 4.37.0-rc2 / Mathlib 0c200c9b everywhere from 1 Jan.**
  - Elaboration census on 4.37: miniF2F Valid 244/244, miniF2F Test 242/244, PutnamBench 652/672 and dev panel 692/710.
  - On 4.37 the verifier's sorry check is silently disabled; the `pe_lean437` shim restores it.
- **Driver v2** (Eagle, 31 Dec):
  - It removes the 511 false closes: logged-but-recovered errors 49%, self-reference 45%, leftover metavariables 6%.
  - Full re-baseline: +159 / −3 verified items, net **+156**, and 0 solved-but-unverified in all 24 cells. The −3 is one item lost through search-path divergence; v2 doesn't reject it.
  - **Rule:** compare counts only within one driver version.
  - Notes: [january_eval_notes.md](https://github.com/plumsirawit/learned-variable-recurrence/blob/prover-euler/reports/prover_euler/january_eval_notes.md).
  - The private body is in the director folder on Euler and was relayed to ribeiro.
- **Hardware parity:** an RTX 4090 matched the L40S 50/50, and an RTX 2080 Ti with the KV-cached decoder also matched 50/50.

### 3.6 Follow-ons F1–F4: small ablations for the January recipe

Fixed specs: `reports/science_v2/followons/`. Plum decides adoption.

| Test | Question | State tonight |
|---|---|---|
| F1 | Goal-text loss vs tactic-only loss (R-LN-inj, D4) | **Do not adopt.** G-all raises tactic dev NLL per character in both architectures: R-LN-inj +0.085 / +0.077, D4 +0.076 / +0.079. G-sum shows no detectable difference (−0.0009). Fred 5dd8ed49; Zack's F1 report on `track-d2-zahedi`. |
| F2 | Rename/shuffle augmentation | **Do not adopt.** No detectable difference: A1 vs A0 −6 / 1,420 proofs (−0.42 pts, exact p 0.55); per seed −1.69 / +0.85 pts. Dev NLL change +0.004 / −0.001, under the 0.01 harm rule. Fred cb7e4334. |
| F3 | Muon vs AdamW, cosine vs warmdown | **Default stays AdamW + cosine; Muon is a strong candidate.** Muon lowers tactic dev NLL by about 0.02 nats/char (3–4%) in all 4 R-LN-inj comparisons and all 3 available D4 ones. Warmdown: no detectable difference. One D4 run stopped at 25k steps, so the frozen rule is formally not met. Adopting Muon needs that run plus an lr check below 0.01 (about 1.6 GPU-h). Fred d3a693d8. |
| F4 | V64 value head for search | **Dropped.** The calibration gate passed (AUC 0.876 / 0.908), but panel search got worse: −20 / 1,420 (−1.41 pts, p 0.035). Fred 0831785c. |

---

## 4. Data: LVR-FormalMath

| Release | Date | Content | Location |
|---|---|---|---|
| v0.3.2 | 27 Dec | 931,060 distinct Mathlib goal–tactic pairs (1.16M occurrences) | HF `plumsirawit/LVR-FormalMath-v0.3.2` |
| v0.4 | 28 Dec | Reviewed Mathlib content, same counts; Formalpedia withheld | HF `plumsirawit/LVR-FormalMath-v0.4` (462fc86) |
| v0.5 | 30 Dec | Rights-cleared multi-source release | HF `plumsirawit/LVR-FormalMath-v0.5` (cc290863) |
| v0.5-clean | 30 Dec | Independent auditor's fork; **January fallback** | HF `plumsirawit/LVR-FormalMath-v0.5-clean` (f096bfc5) |
| **v0.6** | **31 Dec** (freeze-01) | January pretraining data: 2,147,143,359 unique supervised characters (1.769B permissive + 378.4M CC BY-SA), 10 configs, ATOM v1.1 view, Lean 4.37 | HF `plumsirawit/LVR-FormalMath-v0.6` (65426d5b), Drive mirror, Euler PROJECT backup |

**v0.6 (released 31 Dec about 19:00 CET, after Plum's digest approval):**
- **Sources:** all 7 external sources traced on Lean 4.37. They are Mathlib, Workbook, Numina, Formalpedia core, computational certificates, Goedel-V2 and Nemotron (CC BY and CC BY-SA kept as separate configs), plus STP and filtered LWM.
- **Admitted so far:** about 2.15B supervised characters per config across 10 configs, before cross-config dedup. The floor was 0.5B and the stretch goal 2B.
- **Goedel-V2:** a parent-binding defect was fixed (v2), and 41.4M rows were admitted.
- **Next:** STP and LWM screening, cross-config dedup, the competition holdout report and offline verification. Then digests to Plum by 5 Jan 18:00.
- **Next:** v0.6.1 exact-digest approvals by 5 Jan 18:00 (Cobra). Cobra projects about 3.5B characters for the next increment. The fallback stays `v0.6@65426d5b`.
- **Details:** Cobra's feasibility report (`docs/formalmath_03/STATUS.md` on `lvr-formalmath-03`) and the release record on `lvr-formalmath-euler` in `proto-lean-corpus` (af33817).

---

## 5. Releases and website

**Hugging Face:**
- `plumsirawit/LVR-Prover-v0` (12 models, revision ded5117e)
- `plumsirawit/LVR-Prover-v0-EI` (6 fine-tunes, revision 14f5cb63, `base_model_relation: finetune`)
- the dataset releases above

The checksums and private archives are listed in [ARTIFACT_LOCATIONS.md](ARTIFACT_LOCATIONS.md).

**Website** (`gh-pages`): the results switcher, the research log and a live demo.
- **Demo:** `v0-EI` R-LN-42M seed 1 (float16, 84 MB) runs in the visitor's browser. Every tactic is checked by a sandboxed Lean service: the queue is on the public VM, and the worker is on swart.
- **Playground:** a lean4web instance.
- **Operations:** the service files are in `scripts/website_lean/`. swart has no auto-restart, so the tmux sessions `leancheck` and `playground` must be restarted by hand after a reboot.
- **Tonight's update (gh-pages 000f44ad, 5386b057, 52f23ecc):** demo switched to the posttrained R-LN-42M; follow-up A lead study with 8/32-expansion views; a Posttraining study; research log chapters "28–29 Dec · Testing on miniF2F" and "30–31 Dec · Learning from proofs"; v0.6 release entry.
- **Lean service fixes tonight:**
  - After the VM reboot (17:13 CET) the queue started before Tailscale had its address, so no worker could connect. A systemd drop-in now waits for the address.
  - Kernel errors such as "declaration has metavariables" were misread as statement errors and stopped the demo search. They now count against the candidate tactic only (main 606e07fe, deployed on swart).

---

## 6. Infrastructure

**Euler (`-A ls_math`, D-MATH shareholder pool):**
- **Hardware:** 28 nodes of 2× RTX 4090 and 16 nodes of 1× RTX Pro 6000.
- **Our working limits:** ≤ 16 GPUs, ≤ 256 cores and ≤ 1,024 GB at once; FormalMath CPU ≤ 512 cores in bursts.
- **Rules:** Slurm only, never compute on the login node. Watch the queue rate, not totals.
- **January pretraining window:** 8 nodes × 2 RTX 4090, 6–14 Jan.

**UZH machines:**
- **zahedi:** 3× L40S. Ours until 31 Dec 23:55.
- **swart and ribeiro:** 1× L40S each. ribeiro is extended for Robert 1–8 Jan.
- **Storage:** /home is a small NFS quota, so large files go in /tmp/spongn.
- **Neighbour rule:** dquell runs nice-19 jobs. Use the voluntary handoff or co-residence, and never signal another user's processes.

**Storage and Drive:**
- Plum's Drive (`gdrive:`) holds the folders `lvr-prover-artifacts`, `lvr-inbox-*`, `lvr-ribeiro-ei-private` and `proto-lean-corpus`. The rclone remotes on ribeiro and Euler have full-Drive scope, so agents write only to their own folders.
- The index of large artifacts is [ARTIFACT_LOCATIONS.md](ARTIFACT_LOCATIONS.md).

---

## 7. Owner rules in force

- Every public upload needs Plum's approval of the exact package digest.
- Public git holds aggregates only: no private traces, problem-level results, keys, checkpoint contents or private transfer identifiers.
- v0.3.2, v0.4 and v0.5 are immutable. miniF2F, PutnamBench and the dev panel are never training targets, and miniF2F Test is reserved.
- Lean 4.37.0-rc2 / Mathlib 0c200c9b for all new work from 1 Jan. Work in flight is exempt.
- Never backdate. Never signal another user's processes.
- The January decisions are in director note 08bdbc40 (`reports/handoff/notes_from_director/2026-12-30_january_recipe_decisions.md`) and its addenda:
  - pretraining 6–14 Jan on v0.6 (fallback v0.5-clean), with the ATOM view, tactic-only loss, sqrt-family sampling and bf16 autocast with fp32 master weights;
  - models R-LN-inj-100M, D-100M and D-650M, two seeds each;
  - posttraining deadline about 24 Jan.

---

## 8. Open items for January

1. **The January pretraining runner is the main schedule risk.**
   - Eagle needs a prep note to start building it 1–5 Jan: DDP on 8 × 2 RTX 4090, the sqrt-family sampler, the ATOM view and target-preserving projection.
   - Eagle also suggests a shakedown on v0.5.2. Note that v0.5.2 is on hold; the fallback is v0.5-clean.
   - The runner is independent of the recipe details, so make depth and dense size parameters.
2. **Owner decisions:**
   - r̄ = 3 or 6;
   - adopting the F1–F4 results;
   - the posttraining deadline (proposed 24 Jan 23:59);
   - v0.6 approval at the freeze;
   - the team structure and cost for January.
3. **January follow-ups listed by Science** ([JANUARY_FOLLOWUPS.md](science_v2/followons/JANUARY_FOLLOWUPS.md), fcb1e414):
   - the D4 completion block, if tonight's rerun doesn't finish;
   - Pilot A (negative-aware loss);
   - a one-point Muon grid extension (lr 0.005), if F3 makes it relevant.
4. **Archive before access ends:**
   - Robert's original EI checkpoints and logs on ribeiro `/tmp`, by 8 Jan;
   - zahedi and swart leftovers: Fred's three swart archives and the zahedi follow-on runs (F1–F3, 35 checkpoints) were copied to the laptop tonight and verified; mirror to Drive. The rest stays under Zack's chapter inventory.
5. **PutnamBench:** 20/672 statements don't elaborate on 4.37, and models are near zero. It stays dropped until the models improve.
6. **Euler storage:** home 41.2/45 GB. The scratch file count is above its soft quota, and scratch is purged after about 2 weeks untouched.

---

## 9. Cost and team (for Plum to complete)

- **Agents in this chapter:** 9 active at the peak (Dante, Zack, Eagle, Fred, Ralph/Robert, Cobra, Apex, Boulder), across Claude, Codex and Gemini.
- **Biggest token users:** the high-frequency check-in loops (Zack about every 10–30 min, Fred at :13/:43, director crons).
- **January suggestion:** fewer always-on loops. Agents run batch jobs and report at milestones, and humans or the director check in on events rather than timers.
- **January team structure:** Plum decides with the other humans and Eigen. Tonight Zack and Dante close; Robert closes after ribeiro (8 Jan); new agents may be spawned.
