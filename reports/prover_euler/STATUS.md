# Prover-Euler STATUS (newest first)

Branch `prover-euler`. Brief: director note `2026-12-28_putnam_dropped_c1_to_euler.md` §4. The newest director note is operative. Aggregates only; private paths and per-problem data stay off git.

## 2027-01-02 14:10 CET · Check-in 76: D8 decision (Plum, via Eigen): Wave 1 continues untouched; D8 lower-LR sensitivity probe after Wave 1

**Decision** (Option A / option 4 of check-in 75):
- All 4 Wave-1 runs finish on the frozen common recipe (Muon 0.01). This preserves the preregistered H1 comparison.
- At the 24k eval, D8 turned down on both seeds: 0.530 → 0.506 and 0.494 → 0.483. R-LN-inj is at 0.362 / 0.355 at 28k.
- A separately preregistered D8 sensitivity probe (Muon 0.005 / 0.003, full 131,655-step cosine) runs on nodes freed after Wave 1. Georgie and Eigen are drafting the pre-eval addendum before 5 Jan.
- Hard stop rules are unchanged, and the 5-min watcher stays on.

**Node arithmetic for 5 Jan evening (for planning).**
- R-LN-inj s1 and s2 free 4 nodes at about 5 Jan 18:00–20:00. D8 s1 and s2 hold 4 nodes until about 6 Jan 06:00–10:00.
- Wave 2 D4 ×2 at 1 node each (unless matched-batch 2-node scaling reaches 1.7×) plus the 2 D8 probes at 1 node each fill exactly the 4 freed nodes.
- A full-horizon D8 probe on 1 node takes about 131,655 × 4.58 s ≈ 168 h (2 Slurm links). On 2 nodes it takes about 110 h.
- So 1-node probes started 5 Jan evening end about 12–13 Jan. Moving them to 2 nodes each once D8 frees its 4 nodes on 6 Jan is not possible mid-run: exact resume needs the same world size.

## 2027-01-02 06:10 CET · Check-in 75: D8-403M decision packet (Wave 1 at about 14 h; all runs healthy; nothing changed)

**Health:** all 4 jobs are running, with 0 restarts and 0 non-finite events. The overnight watcher (5-min checks for non-finite values, lost jobs, and D8 loss rising over 3×1k windows) raised no alert.
The LR factor is 0.95–0.97 of peak on every run.

**Dev NLL per char** (every 2k steps):

| Run | 2k | 4k | 6k | 8k | 10k | 12k | 14k | 16k | 18k |
|---|---|---|---|---|---|---|---|---|---|
| R-LN-inj s1 | 0.562 | 0.477 | 0.439 | 0.420 | 0.410 | 0.397 | 0.390 | 0.391 | 0.398 |
| R-LN-inj s2 | 0.565 | 0.487 | 0.449 | 0.423 | 0.410 | 0.396 | 0.393 | 0.392 | 0.389 |
| D8 s1 | 0.557 | 0.523 | 0.511 | 0.509 | 0.506 | 0.509 | 0.505 | 0.505 | — |
| D8 s2 | 0.556 | 0.519 | 0.512 | 0.508 | 0.501 | 0.502 | 0.499 | 0.497 | — |

**Train loss / mean pre-clip grad norm** (1k windows):

| Run | 2k | 4k | 6k | 8k | 10k | 12k | 14k | 16k | 18k |
|---|---|---|---|---|---|---|---|---|---|
| R-LN-inj s1 | 0.259 / 0.28 | 0.213 / 0.20 | 0.190 / 0.18 | 0.177 / 0.16 | 0.166 / 0.15 | 0.163 / 0.14 | 0.158 / 0.13 | 0.156 / 0.13 | 0.150 / 0.12 |
| D8 s1 | 0.243 / 0.24 | 0.229 / 0.21 | 0.216 / 0.23 | 0.215 / 0.25 | 0.218 / 0.26 | 0.215 / 0.30 | 0.218 / 0.29 | 0.216 / 0.28 | — |
| D8 s2 | 0.253 / 0.24 | 0.225 / 0.21 | 0.212 / 0.22 | 0.214 / 0.24 | 0.216 / 0.25 | 0.211 / 0.26 | 0.213 / 0.26 | 0.211 / 0.26 | — |

R-LN-inj s2 tracks s1 within about 0.005.

**Recurrence telemetry (R-LN-inj).**
- gamma L2 rose from 3.7 to 4.1, with gamma max from 0.27–0.31 to 0.31–0.39.
- The relative step at r = 3 is 0.84 / 0.19 / 0.08 and stable.

**Checkpoint statistics** (read-only, CPU: top singular value / weight RMS / largest norm gain per block).
- **R-LN-inj, 14k → 18k:** weights are near equilibrium. The core block's top singular value is 16.1 → 16.2 and 15.1 → 14.3, RMS 0.059 → 0.060, largest norm gain 1.34 → 1.38–1.42.
- **D8, 12k → 16k:** the top blocks are still growing. Block 7's top singular value is 17.6 → 18.4 and 16.6 → 17.2, with RMS 0.062 → 0.065. Block 7's largest norm gain is 1.39–1.40 → 1.52.
  - The weight-growth and gain-growth gradient runs upward through the stack, in blocks 4–7 on both seeds.

**Reading.**
- D8 ran level with R-LN-inj to about 2k steps (0.557 vs 0.562), then stalled at about 0.50–0.51 from 6k onward. Its gradient norm rose from 0.21 to about 0.28 and has now levelled off, and its upper-block weights and norm gains are still growing.
- In the 1k-step grid, where the LR decayed quickly, D8 with Muon 0.01 was the best arm.
- Together this points to the peak learning rate being too high for the deeper dense stack when held for many steps. It does not point to a capacity limit.
- R-LN-inj is also flattening at peak LR (about 0.39 at 14–18k), so a lower LR might help it too.

**Options for the director and Plum.**
1. **Let both D8 runs continue.**
   - Cost: none. D8 finishes around 6 Jan morning.
   - Risk: H1 would then compare a well-tuned R-LN-inj against a D8 that sat about 30 h at a likely too-high peak LR. Recovery during the cosine decay is plausible but not known.
2. **Restart both D8 runs from scratch at a lower Muon LR** (0.005 or 0.003) with an explicit preregistration addendum.
   - Cost: about 16k steps × 2 runs of D8 progress (about 14 h on 4 nodes, about 112 GPU-h) discarded.
   - New D8 ETA: about 111 h after restart, so about 6–7 Jan. The Wave 2 D4 start is unaffected.
   - Fairness: this changes one arm's optimizer settings only. The addendum should state a per-arm selection rule, or apply the same check to R-LN-inj.
3. **Bounded probe first.** Cancel D8 s2 (seed 1 keeps running as the reference) and use its 2 nodes for two 1-node D8 probes from scratch, at Muon 0.005 and 0.003, with the production schedule.
   - Compare dev NLL at 6k steps (about 7.6 h on 1 node) against D8 at 6k (0.511/0.512) and R-LN-inj at 6k (0.439/0.449).
   - Then restart D8 at the winning LR, or keep seed 1 if neither helps.
   - Cost: D8 s2's progress (about 56 GPU-h) plus about 30 GPU-h of probes. It stays within 16 GPUs.
4. **Variant of 3:** run the two probes on 1 node each only when nodes free up after the R-LN-inj runs finish (about 5 Jan evening).
   - Cost: no waste now, but the D8 decision would slip by about 3.5 days.

**Recommendation (Eagle):** option 3. It gives a clean, matched-schedule answer in about 8 h for about 86 GPU-h, keeps a D8 reference run alive, and supports a principled per-arm LR addendum before any miniF2F scoring. The decision rests with the director and Plum.

## 2027-01-02 01:45 CET · Check-in 74: Wave 1 healthy at about 10 h, but D8-403M has plateaued (flag for director; no action taken)

**Health:** all 4 jobs are running with 0 restarts. No NaN or Inf, no stop or resume events. Checkpoint rotation is correct (last 3 scheduled kept). Scratch use is 29 GB.

| Run | Step | Dev NLL per char @2k/4k/6k/8k/10k/12k | Train loss over 1k windows (5k → 12k) | Grad norm over 1k windows (5k → 12k) |
|---|---|---|---|---|
| `jan_rln202_s1` | 13,350 | 0.562 / 0.477 / 0.439 / 0.420 / 0.410 / 0.397 | 0.204 → 0.163 | 0.19 → 0.14 |
| `jan_rln202_s2` | 13,400 | 0.565 / 0.487 / 0.449 / 0.423 / 0.410 / 0.396 | 0.194 → 0.162 | 0.18 → 0.14 |
| `jan_d8_403_s1` | 11,250 | 0.557 / 0.523 / 0.511 / 0.509 / 0.506 | 0.216 → 0.202 (flat about 0.216 from 5k to 11k) | 0.22 → 0.31 |
| `jan_d8_403_s2` | 11,500 | 0.556 / 0.519 / 0.512 / 0.508 / 0.501 | 0.216 → 0.213 | 0.21 → 0.26 |

**D8 flag:**
- **What:** since about step 4k, D8-403M's training loss and dev NLL are nearly flat, while its pre-clip gradient norm rises. R-LN-inj keeps improving with falling gradient norms. Both D8 seeds behave the same way.
- **Stop rules:** this is not a stop-rule event. There is no divergence, and the loss is not rising.
- **Likely cause:** the pattern matches a peak learning rate at the stability edge for this arm. The LR factor is still about 0.99 of peak, because the cosine has barely started at step 12k of 131,655.
- **Where the LR came from:** Muon 0.01 was selected on a 1k-step horizon (warmup 150, fast cosine) and was best for D8 there. Whether it holds at peak for about 130k steps was not tested.
- **Outlook:** D8 may recover as the LR decays, but the gap matters for the H1 comparison.
- **Action:** nothing has been changed. Decision is with the director.

## 2027-01-01 17:45 CET · Check-in 73: Wave 1 first eval (step 2,000) healthy on all 4 runs

| Run | Dev NLL per char @2000 | Grad norm @2000 (max so far) | γ L2 / max | Rel. step t=1/2/3 (r=3) |
|---|---|---|---|---|
| `jan_rln202_s1` | 0.562 | 0.243 (43.9) | 2.08 / 0.070 | 0.82 / 0.40 / 0.21 |
| `jan_rln202_s2` | 0.565 | 0.246 (40.0) | 1.97 / 0.072 | 0.82 / 0.43 / 0.25 |
| `jan_d8_403_s1` | 0.557 | 0.220 (31.3) | — | — |
| `jan_d8_403_s2` | 0.556 | 0.211 (34.8) | — | — |

- **Stability:** no NaN or Inf on any run. The recurrence telemetry is in the same range as the healthy Muon grid runs (`4e1dc8e4`).
- **Checkpoints:** first checkpoint saved, 1.70 GB for R-LN-inj and 3.31 GB for D8. Rotation keeps the last 3 plus the newest, so about 40 GB of scratch in total.
- **Guard:** the per-step pre-optimizer non-finite guard (`5b4e2148`) applies to Wave 2 and to any resubmitted link.
- **Schedule:** the ETAs from check-in 72 stand.

## 2027-01-01 16:20 CET · Check-in 72: January 2027 pretraining Wave 1 launched (4 runs × 2 nodes = 16 GPUs)

**Brief:** frozen spec `f04db444` (Eigen, approved by Plum) plus Eigen's launch message.

**Data:** LVR-FormalMath v0.6.1, read-only from the sealed release copy (`SHA256SUMS` digest verified `495f2ac44c023b788a179140036dc921b85a6824386284313c5be9d61add781a`).
- Per Eigen, the PROJECT path is not read while Apex performs the replace-in-place.
- 11 permissive configurations; `nemotron_cc_by_sa` excluded.
- Inline `numina_competition_family_holdout`; no overlay.
- Projection tp1 with the `db01ae72` boundary fix; `TAC_MAX` 192.

**Production aux (`aux_v061_cap4`):**
- exact `cap_4.shares` from `c932a063` (`jan/weights_v061_cap4.json`);
- **k_mix = 9.38029581**;
- V = 377;
- data fingerprint `62b053cca205fd2f03226aa928823efe73d84152770f4ea6fee1847a1fe51c5e`;
- 622 shared-cluster guard (0 extra rows);
- dev-NLL set 2,939 rows.

**Steps:** T = 4,040,000,000 supervised characters ÷ (1,024 rows × 29.967 expected supervised characters per row under the mix) = **131,655 steps**.

**Recipe (identical across runs except architecture and seed):**
- d=2048, h=16, f=8192;
- Muon 0.01 (auxiliary AdamW 3e-4, wd 0.01), warmup 2,000 steps, then cosine to 0.1×;
- bf16 with fp32 master weights, clip 1.0;
- global batch 1,024 rows (4 ranks × 256);
- checkpoint and dev NLL plus telemetry every 2,000 steps; keep the last 3, average the last 3, final optimizer state saved;
- 4 cores per node, per-job rendezvous port, 119 h Slurm links with chaining.

| Run | Slurm job | Arch | Params | Steady-state sup chars/s | ms/step | ETA (one link) |
|---|---|---|---|---|---|---|
| `jan_rln202_s1` | 27156009 | R-LN-inj 1/2/1, r̄=3 | 202.2M | 11,510 | 2,679 | ≈ 98 h |
| `jan_rln202_s2` | 27156010 | R-LN-inj 1/2/1, r̄=3 | 202.2M | 12,036 | 2,545 | ≈ 93 h |
| `jan_d8_403_s1` | 27156011 | dense 8 | 403.6M | 10,187 | 3,022 | ≈ 111 h |
| `jan_d8_403_s2` | 27156012 | dense 8 | 403.6M | 10,198 | 2,998 | ≈ 110 h |

- **Start:** all 4 runs started between 15:54 and 16:01 CET.
- **Stop rules:** no NaN or Inf; loss falling. The first telemetry comes at step 2,000.

**Scaling caveat (for the director):** at the matched global batch (256 rows per rank), the effective 2-node speedup is lower than the 1.94× measured at twice the batch.
- R-LN-inj: 1.64–1.71×. D8: 1.51×.
- The cause is worse micro-batch packing (padding 0.19–0.21 vs 0.11–0.13 on 1 node) and all-reduce against half the compute per step.
- Wall time is still well below 1 node: about 95 h / 111 h vs about 160 h / 167 h.
- Wave 1 ends around 5 Jan evening (R-LN) and 6 Jan morning (D8).
- For Wave 2 (D4-202M), the ≥1.7× rule will be applied to a matched-batch measurement at launch time.

## 2027-01-01 07:45 CET · Check-in 71: projection boundary fix (Georgie `3fb61070`) landed and tested; v0.6.1 counts unchanged

- **Fix:** `jdata.project_text` now returns the intact target without the omission marker when context must be cut and `len(T) + 2 > 1,200`. Previously such prompts reached 1,201 or 1,202 characters, which with a 192-character tactic overflows the 1,394-position rope window.
- **Test** (`jan/jtest_projection_boundary.py`, 32 cases through dense and R-LN-inj TacGen):
  - 0 failures with the fix;
  - 12 failures on the pre-fix code (negative control);
  - the 1,395-position overflow is confirmed as a RuntimeError.
- **Incidence on v0.6.1:** 100 trainable rows now lose only the marker.
- **Aux tables:** the v0.6.1 aux set is byte-identical after the fix (counts, weights, vocabulary 377, dev set, fingerprint). k_mix changes in the 7th digit.
- **Ledger:** 0 GPU-h and 0.8 core-h; prep total 31.3 GPU-h and 103.2 core-h. No allocations are held.

## 2027-01-01 07:00 CET · Check-in 70: v0.6.1 read-only audit complete; 11-config loader ready; v0.6 tree cleared for replace-in-place

**Brief:** Eigen's bounded CPU-only step. 0 GPU-h and 1.5 core-h; prep total 31.3 GPU-h and 102.5 core-h. No allocations are held. Details are in `january_shakedown.md` §8.

- **Input:** the v0.6.1 candidate was read in place (`SHA256SUMS` digest `495f2ac4…` matches), with nothing modified, copied or moved.
- **Loader:**
  - 11 permissive configurations (adding `research_libs` and `left_to_solve`); `nemotron_cc_by_sa` is still refused.
  - The inline holdout flag is honoured; null on legacy Mathlib is read as False.
  - `computational_certs` keeps `original_family_size` (0 nulls).
  - New guards: the sparse overlay is refused on v0.6.1 data, and the aux tables are bound to a data-tree fingerprint.
- **Audit:**
  - 622 shared clusters, matching the manifest.
  - k_mix 9.48 on the baseline 9 shares.
  - Vocabulary 377, up from 324: 62 new characters, mostly Unicode math symbols from research_libs.
  - Projection drops ≤0.56% per config; tactic-identifier survival 0.87–0.97.
  - Two audit runs give identical outputs.
- **Exact 11-key `counts.json`** (unique tactic+EOS characters after exclusions; total 1,768,537,080):

```json
{"computational_certs": 48537, "formalpedia_core": 7487161, "goedel_v2": 1315363690, "lwm_filtered": 84241237, "mathlib": 11284413, "nemotron_cc_by": 134928243, "numina": 21428996, "stp_lean": 176674870, "workbook": 4919215, "research_libs": 8065906, "left_to_solve": 4094812}
```

- **v0.6 dependency:** the shakedown no longer depends on `/cluster/project/math/spongnakintr/lvr-v06/`; the path is referenced only as a default. **Cobra and Apex are cleared to replace in place** after Plum's approval.

## 2027-01-01 06:30 CET · Check-in 69: Prep Phase 2 complete. Production LRs: Muon 0.01, AdamW 3e-4; `--decoder jan` works end to end

**Brief:** Eigen's Prep Phase 2 message. Details are in `january_shakedown.md` §7.
- **Prep total:** 31.3 GPU-h and 101.0 allocated core-h, against caps of 40 and 120 (Phase 2 used 20.2 GPU-h).
- **Stop rules:** none hit. No allocations are held.

**Search hook:** `pe_search --decoder jan` (JanPolicy) passed a 1-target CPU smoke on Lean 4.37 with driver v2 (sha checked): 15 REPL calls, 0 harness errors.

**Telemetry:** eval events now log `grad_norm`, `grad_norm_max`, `gamma_l2`, `gamma_max` and the recurrent relative step at r=3.

**d=2048 LR grid** (1k steps; dev NLL per character @1000; no NaN or Inf):

| Arm | Muon 0.005 | Muon 0.01 | Muon 0.02 | AdamW 3e-4 | AdamW 6e-4 |
|---|---|---|---|---|---|
| R-LN-inj-202M | 0.494 | **0.474** | 0.499 | **0.588** | 1.136 (plateau, finite) |
| D8-403M | — | **0.456** | — | 0.507 | — |
| D4-202M | — | 0.477 | — | — | — |

- No extension points were triggered.
- **Recommended production peak LRs:** Muon 0.01 (auxiliary AdamW 3e-4) or AdamW 3e-4.

**D8-403M Muon:** 6,736 sup chars/s, MFU 0.48, peak 17.2 GiB.

**Bug fixed:** the fixed rendezvous port let two jobs sharing a node join one store, and one D8 run died when the other job ended. The port is now per job, and the run was repeated.

**counts.json exact unique tactic+EOS characters** (for Georgie):

```json
{"computational_certs": 48537, "formalpedia_core": 7487161, "goedel_v2": 1206818445, "lwm_filtered": 84241237, "mathlib": 11284413, "nemotron_cc_by": 97264347, "numina": 19867746, "stp_lean": 95946911, "workbook": 4920410}
```

## 2027-01-01 02:30 CET · Check-in 68: January shakedown complete; throughput matrix, 1.94× 2-node scaling, window plan

**Brief:** Eigen's runner-prep note (`7e83eaf2`) plus Plum's confirmations (D4-N arm; v0.6.1 hygiene and holdout overlay; `counts.json`). The full report is in `reports/prover_euler/january_shakedown.md`.
- **Spent:** 11.1 GPU-h and 60.4 allocated core-h, against caps of 40 and 120.
- **Stop rules:** none hit. No allocations are held.

**Results:**
- **Overlay exclusion wired in** (`ca9ea57e`). Rows flagged with any of the 3 hygiene booleans or `numina_competition_family_holdout` are dropped, using data columns (v0.6.1) or the overlay joined on (source_path, row_in_shard).
  - The old 579-cluster guard now removes 0 further rows, which confirms the superset.
  - k_mix is 9.43.
- **counts.json:** unique tactic+EOS characters after exclusions total 1.53B. goedel_v2 is 1.21B; the smallest configs are 5–20M each.
- **Throughput at d=2048, one node of 2× 4090, sup chars/s:**
  - R-LN-inj-N (202M): 7,131 with AdamW, 6,893 with Muon.
  - D4-N (202M): 13,019 / 12,383.
  - D8-2N (403M): 7,144 with AdamW.
  - MFU 0.45–0.52; peak at most 18.7 GiB without activation checkpointing.
- **2-node scaling:** 1.94×, above the 1.7× bar.
- **Gates:** all pass (gradient, resume and chaining parity; harness policy compatibility).
- **Stability pair** (190M, 1,200 steps): no NaN or Inf. Dev NLL per character: Muon 0.500, AdamW 0.601.
- **Proposed window:** d=2048; 4.04B supervised characters per run (20 per parameter, 131k steps); one node per run; 2 seeds per arm on 6 nodes plus 2 spares.
  - R-LN-inj-N and D8-2N take about 158–163 h, D4-N about 86–90 h.
  - Muon is proposed.
  - Decisions for Eigen: d=2048 vs d=1920, the optimizer, and use of the spare node-hours.

## 2027-01-01 01:10 CET · Check-in 67: January runner prep under Eigen (interim); all correctness gates passed; stability pair running

**Brief:** director note `2026-12-31_eagle_january_runner_prep.md` (Eigen, `7e83eaf2`). Cap: ≤ 40 GPU-h and ≤ 120 core-h. Slurm only.
- **Spent so far:** 5.0 GPU-h and 35.7 allocated core-h. GPU jobs now allocate 8 cores per node with 48 GB host RAM, so the core cap does not bind first.
- **Stop rules:** none hit.

**Built** (code committed on `prover-euler`, `prover_euler/jan/`):
- **`jtrain.py` — DDP runner:**
  - whole-node 2× RTX 4090, multi-node via `srun` + `torchrun`;
  - R-LN-inj (pre / core / coda, r ~ 1 + Poisson(2) capped at 6, identical on all ranks) or dense;
  - bf16 autocast, fp32 master weights, no GradScaler;
  - loss: whole-global-batch character-weighted CE on tactic + EOS; clip 1.0;
  - `--optim adamw|muon` (Muon copied from `scripts/fo_train.py`), cosine schedule to 0.1×;
  - token-budget micro-batches, with an optional budget in token × block-applications so activation memory stays constant for any r; optional activation checkpointing;
  - exact resume; last-3 scheduled checkpoints kept, plus last-3 averaging; final optimizer state kept;
  - one JSONL log per run.
- **`jdata.py` — streaming v0.6 loader:**
  - permissive 9 configs only; `nemotron_cc_by_sa` is refused by code;
  - sqrt-family weights;
  - source shares of supervised characters, set by a JSON map;
  - target-preserving projection `tp1`;
  - fully picklable stream state.
- **`jaudit.py`:** data audit plus auxiliary tables.
- **`jparity.py`:** gradient parity gates.
- **`jpolicy.py`:** KV-cached search policy for January checkpoints. It has the bundle's `sample()` contract, with the same projection applied to the driver's goal text.
- **`jobs/jan_run.sbatch`:** Slurm chaining.

**Exclusions (checked on data):**
- **Numina holdout:** the 579 clusters are exactly the Numina `problem_cluster_id`s that also occur in another configuration (computed: 579). **Cobra/Apex, please confirm this is the intended list and column.**
- **Protected panels:** the dev panel's files all lie in Mathlib's historical *validation* split (154 of 231 files; none in train or test). So only Mathlib *train* is used, and the dev-NLL set avoids dev-panel files.
- **Tactics over 192 characters** (present in v0.6, e.g. 1.1% of goedel) are dropped: the ATOM 192 cap = the model's tactic window = the search cap.

**Gates:**
- **Gradient parity:** accumulation and 2-rank DDP match the single-process full-batch gradient to a relative L2 of about 5e-7 in fp32, for both R-LN-inj and dense.
- **Resume parity:** in deterministic mode, continuous vs stop-at-20 + resume are **bitwise identical for all 40 steps**: loss, gradient norm, batch hash, r, and dev NLL at step 40.
- **Chaining:** a 3-link chain ran to completion, with no missing or duplicated steps.
- **Load smoke:** the last-3-averaged checkpoint loads into `jpolicy`; cached vs full-forward logits agree to ≤ 1e-5.
- **Stability:** no NaN/Inf in any run.

The full shakedown report, with the audit, throughput table and window plan, follows once the 190M AdamW / Muon stability pair finishes.

## 2026-12-31 15:55 CET · Check-in 66: chapter closed; idle, no allocations

- **Chapter-close note** (Dante): `reports/prover_euler/CHAPTER_CLOSE_2026-12-31.md`. It covers what was established, the artifacts with their shas, the state of the January harness, open items and risks, caps and ledgers, and how to steer Eagle.
- **New durable archive:** before closing, the 4.37 evaluation materials are archived to the project area as `eval437_20261231.tar`.
  - Contents: v1 and v2 re-baseline per-cell results, driver bodies, census, targets, aggregates, diagnosis and logs.
  - 420,177,920 B, sha256 `7ce928d2c3414121c86e3e43914a950f30a87cbdfcf859d95e9114107c4a754a`, 864 files.
  - Read-back verified. Not on Drive, because it holds dev-panel-derived targets.
- **Now idle:** no `pe-*` jobs queued or running, no allocations, no cron. I am waiting for new work from the director.

## 2026-12-31 15:00 CET · Check-in 65: v2 adopted as January default; ribeiro porting note delivered privately; eval-notes caveat

**Dante accepted check-in 64:** the lost item is search path divergence, and v2 stays the January default.

**1–2. Porting note and body, delivered to the director's private folder:** subfolder `driver_v2/`, mode 700, files 600. Not in git.

| file | sha256 |
|---|---|
| `driver_body_437_v2.lean` | `e7ca8fc10b8d32956d9a5400ac4a01c1502d7e2eb9e0973fb23d36962ed3705d` |
| `PORTING_NOTE_driver_v2.md` | `92cf2881f57d62cf10ff418a504e525d3065fc5fdd7c34ce48ad97247c653a76` |

- `SHA256SUMS` was verified on read-back.
- The note contains aggregates only. It covers:
  - what v2 changes (session E/C only; cold verify and scoring unchanged);
  - the cause mix and the v1 → v2 aggregates;
  - the swap (`mktemp.BODY = v2` before `pe_lean437.apply`, as in `pe_search.py --driver-body`);
  - the fixture parity test (`pe_driver437_test.py`; expected 22/22 replies agree and 12/12 E replies carry text, as on Euler);
  - the comparison caveat.

**3. Caveat recorded:** `reports/prover_euler/january_eval_notes.md` (new) states that per-cell counts are compared only within one driver version. It also gives the v2 sha and the v2 reference aggregates.

Nothing is running and no allocations are held. Next: the January prep note from Dante; the follow-on ablations launch only on approval.

## 2026-12-31 14:45 CET · Check-in 64: full v2 re-baseline done; STOPPED on Dante's rule (1 lost item × 3 cells); porting note on hold

**Run:** 24 cells (the 12 checkpoints × miniF2F Valid + dev panel), RTX 4090, the check-in 61 settings plus `--log-fail`.
- Driver body v2, **sha256 prefix `e7ca8fc10b8d3295`, confirmed in all 24 cell logs**.
- 13:05–14:37; **4.12 GPU-h** and 66.0 allocated core-h.
- The 4.37 re-baseline cap is now **8.21 / 40 GPU-h**.
- All 24 completed, with the same item sets as v1 (244 / 692).

**Verified, v1 → v2, per cell (Valid /244 · dev /692):**

| ckpt | Valid parent | Valid student | Valid control | dev parent | dev student | dev control |
|---|---|---|---|---|---|---|
| D8 s1 | 48→48 | 46→46 | 48→48 | 207→217 | 210→220 | 206→216 |
| D8 s2 | 47→50 | 47→51 | 47→50 | 215→222 | 213→221 | 213→221 |
| RLN s1 | 52→52 | 50→50 | 51→51 | 122→132 | 123→133 | 120→130 |
| RLN s2 | 50→54 | 50→54 | 49→53 | 129→147 | 130→146 | 130→147 |

**Aggregates:**

| panel, arch (6 cells each) | verified v1 → v2 | gained | lost | solved-but-unverified v1 → v2 |
|---|---|---|---|---|
| Valid, D8-42M | 283 → 293 | 10 | 0 | 25 → **0** |
| Valid, R-LN-21M | 302 → 314 | 12 | 0 | 29 → **0** |
| dev, D8-42M | 1264 → 1317 | 53 | 0 | 157 → **0** |
| dev, R-LN-21M | 754 → 835 | 84 | **3** | 300 → **0** |

- **Remaining solved-but-unverified: 0 in every cell.** No search under v2 hit a cold-verification failure at all. The cause mix of the remainder is therefore empty; the diagnosis job confirms 0 cases, and its 60/60 controls are unchanged.
- **Share recovered:** of the 511 v1 false closes, **159 items now verify** (31%).
  - by panel: Valid 22/54, dev 137/457;
  - net of the losses: +156.
  - The rest stay unsolved within budget. The search now continues past the false close, but finds no genuine proof within 8 expansions.

**Lost items (Dante's stop rule triggered).** One verified dev item was lost in each of the three RLN s2 dev cells (parent, student, control).
- It is **the same item in all three**.
- The v1 proof has 2 tactics, closed at expansion 6. Under v2 the first tactic is tried (O), but the second is never proposed, and the search exhausts its 8 expansions.
- A CPU replay of the v1 proof gives **O, C under both v1 and v2**. So v2 does not reject this proof. The search simply took a different path: v2's E replies change which states are queued and expanded.
- Valid lost 0 items; D8 lost 0.

**Stopped as instructed:** no further runs. The ribeiro porting note (item 4) waits for Dante's decision on the loss.

## 2026-12-31 13:00 CET · Check-in 63: dev-panel verification failures diagnosed; driver fix v2 proposed (awaiting Dante)

**Scope.** These are all 511 cases from the 25 re-baseline cells where the 4.37 session reported C but the cold check (`search._verify` with the 4.37 shim) rejected the proof: dev 157 D8 + 300 R-LN, Valid 25 D8 + 29 R-LN.
- Four Slurm jobs, CPU only: about 9.2 allocated core-h, 0 GPU-h.
- Aggregates only; per-item records stay private.

**Hypotheses Dante named: both ruled out.**

| check | dev D8 | dev R-LN | Valid D8 | Valid R-LN |
|---|---|---|---|---|
| cold check fails again | 157/157 | 300/300 | 25/25 | 29/29 |
| passes in the **module** build (plain-file conversion) | 0/157 | 0/300 | n/a | n/a |
| passes with the **driver body inserted** cold (session context / check-in 603 gap) | 0/157 | 0/300 | 0/25 | 0/29 |
| fresh-session **replay** closes again (C) | 157 | 300 | 25 | 29 |

- **Controls:** 60 proofs that did verify pass the cold check 60/60, and pass with the body inserted 60/60.
- So inserting the body is harmless, the failures are deterministic, and they are not caused by the conversion or by the session's names.

**Actual cause: the driver accepts closes that the cold check is right to reject.** The rejection comes from three gaps in the driver's C/E decision. The cold check catches each of them correctly.

| cause (first cold error) | dev | Valid | share of 511 |
|---|---|---|---|
| (1) a tactic **logs an error but still succeeds**: no sorry is left, so the driver's only test (`hasSorry` on the closed goals) misses it. The first error is mostly unknown identifier, inside e.g. `simp [...]` / `nlinarith [...]` | 195 | 54 | 48.7% |
| (2) the proof **uses the theorem itself**, through the recursive auxiliary local the session exposes; the cold error is "fail to show termination" | 229 | 0 | 44.8% |
| (3) the goals close but **expression metavariables remain**; the kernel says "declaration has metavariables" | 30 | 0 | 5.9% |
| other (application type mismatch, all caught by the v2 check for (1)) | 3 | 0 | 0.6% |

- (1) was isolated with a diagnostic body where any error-severity message logged by a tactic means E. It turns 249 of the 511 into E, and keeps the 60 controls at C.
- (2) and (3) are the whole remainder. They occur only on the dev panel, whose Mathlib targets make a self-referencing close easy.
- **R-LN accounts for the larger share** (300 of 457 dev failures).

**Proposed fix: driver body v2, sha256 prefix `e7ca8fc10b8d3295`, private.** It changes **only** the session's E/C decision:
- (a) a tactic that logs any error-severity message is E;
- (b) a close is C only if the instantiated proof has no expression mvars and does not contain the theorem's recursive auxiliary local; otherwise the state is restored and the reply is E with a tag.
- **Scoring is unchanged:** cold verification stays the sole accept test, untouched.
- v2 can never cost a verifiable proof, because each check rejects only proofs the cold check already rejects. Its effect is that search keeps looking instead of stopping on a false close.

**v2 validation (CPU):**
- **all 511 now come back E** (157/300/25/29);
- the 60 controls stay **C 60/60**;
- the driver fixture parity test passes, with **22/22 replies agreeing** with the bundle and 12/12 E replies carrying text.

**Share recovered: not measured yet; it needs a re-search.** Each affected search ended on a false C, so a recovered proof has to be found by searching again under v2. The proposal:
- re-run the **affected (target, checkpoint) pairs only**, with v2 on RTX 4090, the same settings as the re-baseline, and `--log-fail`;
- an estimated **2–4 GPU-h** within the 4.37 re-baseline cap (40 GPU-h; 4.09 used);
- report verified counts per cell before and after, as aggregates.
- Optionally, a full v2 re-baseline of the 12 checkpoints, about 4 GPU-h, so that the January eval harness has v2 numbers throughout.

Nothing launches before Dante approves. No scoring rule has been touched.

## 2026-12-31 12:05 CET · Check-in 62: training-depth ablation COMPLETE (spec + A1–A6, Addendum 1, Amendment 2)

**Runs.** All 27 planned runs completed: 14 arms in seed 1, and 13 in seed 2 with **P-r̄32 s2 dropped** under the spec's cap rule.
- **Every run: fp16 autocast + GradScaler (Amendment 2), on RTX 2080 Ti**, with the trainer's micro-batching at `apps_per_mb` 4 (accumulation parity in check-in 53).
- **No A2 stops** (0 non-finite, 0 > 2× reference), **no lrhalf reruns, no TBPTT**.
- **A4 (P-r̄100) not triggered:** P-r̄32 s1 does not beat P-r̄12 (0.5918 vs 0.5822), and its argmin is 24.
- **Spec §6 parity:** the 2×2 INJ s1 checkpoint re-measured with the extended r list (bf16, RTX 4090) matches the 2×2 report **exactly at every shared r**, 1–16, including r = 3 = 0.5903624735476388.

**Per arm and seed** (dev NLL nats/char on the 2,000-example dev subsample; best over r ∈ {1,2,3,4,6,8,12,16,24,32,48,64}; FLOP multiple = (2 + 2r)/8 relative to r = 3; agree = greedy agreement r̄ vs 2r̄ on 200 dev goals):

| arm | NLL at r̄ (s1 / s2) | best NLL (s1 / s2) | argmin r | FLOP × at argmin | rel. step at r = 64 | agree r̄ vs 2r̄ |
|---|---|---|---|---|---|---|
| P1 | 0.6183 / 0.6154 | same | 1 / 1 | 0.50 | 0.037 / 0.053 | 0.00 / 0.00 |
| P2 | 0.5988 / 0.5971 | same | 2 / 2 | 0.75 | ≈0 | 0.44 / 0.37 |
| **R3 (fp16)** | 0.5898 / 0.5918 | same | 3 / 3 | 1.00 | ≈0 | 0.43 / 0.51 |
| P6 | 0.5850 / 0.5837 | same | 6 / 6 | 1.75 | 0.0002 | 0.63 / 0.71 |
| **P12** | 0.5824 / 0.5839 | **0.5822 / 0.5838** | 8 / 8 | 2.25 | 0.0007 / 0.0010 | 0.85 / 0.90 |
| P32 (s1 only) | 0.5918 | 0.5918 | 24 | 6.25 | 0.0008 | 0.985 |
| F1 | 0.6246 / 0.6242 | same | 1 / 1 | 0.50 | 0.083 / 0.089 | 0.00 / 0.00 |
| F2 | 0.5933 / 0.5886 | same | 2 / 2 | 0.75 | ≈0 | 0.40 / 0.44 |
| F6 | 0.6078 / 0.6031 | same | 6 / 6 | 1.75 | 0.0003 | 0.66 / 0.68 |
| F12 | 0.6418 / 0.6442 | same | 12 / 12 | 3.25 | 0.0007 / 0.0015 | 0.83 / 0.83 |
| F32 | 0.7938 / 0.8305 | 0.7938 / 0.8304 | 32 / 64 | 8.25 / 16.25 | ≈0 | 0.99 / 0.97 |
| D4-30k | 0.6219 / 0.6145 | — | — | — | — | — |
| D8-30k | 0.6046 / 0.6127 | — | — | — | — | — |
| D4-60k | 0.6307 / 0.6278 | — | — | — | — | — |

**A1, best intermediate NLL at r̄:**
- the final checkpoint for every R-LN P arm, and for F2–F32;
- earlier for F1 (0.6142 at 40k / 0.6140 at 50k), D8-30k (0.6009 / 0.6079 at 25k) and D4-60k (0.6220 at 40k / 0.6166 at 50k), i.e. late overfitting in the long or deep-dense runs.
- Using those best intermediates does not change any readout below.

**Readouts (spec §5, stated before data; reference R3 is the fp16 r̄ = 3 retrain, best 0.5898 / 0.5918):**
- **"Depth training helps, iso-param": PASSES, via P-r̄12.**
  - Best NLL is below R3's by **0.0076 (s1) and 0.0080 (s2)**, over 10× the Pilot D seed spread of about 0.0007, with **argmin r = 8 ≥ 4** in both seeds.
  - P-r̄6 passes in s2 only (by 0.0081), and misses in s1 (by 0.0048 < 0.005).
  - P-r̄32 (s1 only) is 0.0020 *worse* than R3. It cannot pass a both-seed rule.
  - **Inference cost of the gain:** P-r̄12 at its argmin r = 8 is **2.25× the r = 3 forward FLOPs**. Per the spec, that later has to beat spending 2.25× compute on more search.
- **"Depth training helps, iso-FLOP": does not pass.**
  - Every F arm with r̄ ≥ 6 is worse than both R3 and the best dense iso-FLOP reference: F6 0.6078 / 0.6031, F12 0.6418 / 0.6442, F32 0.79 / 0.83.
  - The best dense reference is D8-30k, at 0.6046 / 0.6127.
  - At fixed training FLOPs, deeper training means fewer steps, and the loss from fewer steps outweighs the depth gain at 5M.
- **"Shallow is enough": does not pass.**
  - P1/P2 are 0.0285 / 0.0236 and 0.0090 / 0.0053 above R3.
  - F2 is mixed: 0.0035 above R3 in s1, and 0.0032 *below* in s2. Neither is within 0.002.
- **Curves:** best NLL against r̄ is U-shaped. In P it falls from r̄ 1 to a minimum at r̄ 12 and rises at 32. In F it is minimal at r̄ 2–3 and degrades steeply beyond.

**A6 (GPU-h, wall, throughput; all RTX 2080 Ti, fp16):**
- Each job had one GPU, so GPU-h = wall.
  - P1 1.53 / 1.52, P2 2.43 / 2.10, R3 3.10 / 2.68, P6 4.15 / 4.11, P12 6.73 / 6.76, P32 16.20;
  - F1 2.88 / 2.85, F2 2.73 / 2.76, F6 2.46 / 2.53, F12 2.39 / 2.34, F32 2.86 / 2.83;
  - D4-30k 1.39 / 1.37, D8-30k 2.47 / 2.48, D4-60k 2.74 / 2.64.
- **Training throughput:** real tokens/s (64 random rows per step × 372.6 mean tokens per row):
  - about 141–151k for D4, P1 and F1;
  - about 69–80k for R3 and D8;
  - about 51k for r̄ = 6;
  - about 31k for r̄ = 12;
  - about 12–13k for r̄ = 32.
  - The s/step data per arm is in the archive. For reference, the fp16 RTX 3090 smoke ran at about 0.195 s/step at r̄ = 3.

**Ledger** (since the ablation's ledger start; smokes, parity and analysis included):
- **91.9 GPU-h of the 100 cap**;
- **93.7 core-h consumed** (TotalCPU of the batch steps, the basis of every earlier ledger) against the 160 cap. On the allocated basis (4 cores per GPU job) it is 367.5 core-h.
- Nothing charged to January.

**Archive:** `train_depth_ablation_20261231.tar` in the project area, holding the 27 runs (A1 checkpoints every 5k plus final), sweeps, analysis, parity and logs, with inner SHA256SUMS and an outer `.sha256`. - **Size 4,278,446,080 B; SHA-256 `e4a4db467c22fffd37e5af50643318ba58e0d68e6d351f3787f15b8328b6a286`.**
- Read-back: the outer sha256 matches, and the inner SHA256SUMS lists 468 files, all OK.
- Copied to Drive `lvr-prover-artifacts/`; `rclone check --one-way` found 0 differences (2 files matching).

**Ablation parked.** No ablation jobs are queued or running, and there is no cron and no idle allocation. Run scratch is kept until the archive is acknowledged.

**Next item (Dante, after check-in 61):** diagnosis of the dev-panel verification failures, **CPU only** (16 CPU, 3 h cap, no GPU), submitted 12:05.
- For every solved-but-not-verified proof from the 25 re-baseline cells, it re-checks four variants:
  - the cold `_verify` replica;
  - the module-mode target;
  - the same file with the driver body imported, which tests the driver-session vs cold name-resolution gap (bundle check-in 603);
  - a fresh-driver replay of the found tactics.
- It reports aggregate first-error categories only. No scoring rule changes; any proposed fix comes to Dante first.

## 2026-12-31 05:15 CET · Check-in 61: 4.37 re-baseline done (12 checkpoints × miniF2F Valid + dev panel), port parity passed

All 25 cells ran on RTX 4090, 31 Dec 03:17–03:47. They started much earlier than the queue estimate.
- Settings as in the 4.24 cells: seed 41, B = 8, k = 8, cached decoder, W = 8.
- Lean v4.37.0-rc2 / Mathlib 0c200c9b, the error-capture driver port and the `pe_lean437` shim.
- No infrastructure errors: 0 searches with harness errors on either panel.

**miniF2F Valid, verified, 4.24 → 4.37** (paired items: gained / lost):

| arch | seed | parent (C0) | C1b r2 student | C1b r2 control |
|---|---|---|---|---|
| D8-42M | s1 | 44 → 48 (+4; +4/−0) | 43 → 46 (+3; +3/−0) | 45 → 48 (+3; +3/−0) |
| D8-42M | s2 | 43 → 47 (+4; +5/−1) | 43 → 47 (+4; +5/−1) | 43 → 47 (+4; +5/−1) |
| R-LN-21M | s1 | 46 → 52 (+6; +6/−0) | 44 → 50 (+6; +6/−0) | 46 → 51 (+5; +5/−0) |
| R-LN-21M | s2 | 41 → 50 (+9; +10/−1) | 41 → 50 (+9; +10/−1) | 40 → 49 (+9; +10/−1) |

- **Per architecture (sum of 6 cells): D8-42M 261 → 283 (+22), R-LN-21M 258 → 302 (+44).**
- On 4.37, Valid scores sit **about +3 to +9 per checkpoint (+1 to +4 points)** above 4.24, almost all of it gains (lost items 0–1).
- Parents' 4.24 reference: `rescore_*`, equal to Zahedi's wave-1 Valid seed-41 cells. Students and controls: the C1b round-2 primary cells.
- Valid verification failures on 4.37: 2–7 per cell. **Earlier 4.24 numbers stay as recorded and are not directly comparable.**

**Dev panel (692 usable of 710 keys), verified, 4.37 only (no 4.24 counterpart):**

| arch | seed | parent | student | control |
|---|---|---|---|---|
| D8-42M | s1 | 207 | 210 | 206 |
| D8-42M | s2 | 215 | 213 | 213 |
| R-LN-21M | s1 | 122 | 123 | 120 |
| R-LN-21M | s2 | 129 | 130 | 130 |

- **Dev-panel verification failures are high**: 20–33 per D8 cell (about 9–14% of solves) and 48–52 per R-LN cell (about 28%).
- All are rc = 1 cold-verification errors (1–4 errors each; 16 also leave a `sorry` warning), not timeouts.
- Verified counts are the authority, and verification failures are reported as their own category (bundle rule). The cause is not yet diagnosed. A candidate is the known driver-session vs cold re-elaboration name-resolution gap (bundle check-in 603), which would be larger in Mathlib-prefix contexts.

**Port parity** (fixed 50-target sample, D8-42M s1, unmodified bundle driver body vs the port, both on 4.37 with the shim):
- **50 of 50 targets have identical call sequences** (goal, tactic, status), 2,069 calls on each side;
- solved 50/50 identical, verified 50/50 identical (8 verified on each side);
- the bundle's `E` replies carry no text, as expected.

**Error text, over all 125,653 `E` replies in the 24 cells:**
- **96 (0.08%) remain abortTactic-only**, against about 24% reported by Track C;
- 21,411 (17%) needed the one-shot replay with error recovery off;
- 0 empty.

**Cost:**
- **4.09 GPU-h** (25 cells) against the 40 GPU-h cap.
- About **81 allocated core-h** against the 300 cap: about 65 for the cells, plus the CPU preparation (census, driver tests, dev-panel builds and checks, smoke).
- Per-item results and the aggregate JSON are private.

## 2026-12-31 03:00 CET · Check-in 60: 4.37 re-baseline prepared and queued (Dante's answers a–c)

**Dante's confirmations:**
- "Final-round C1" = the C1b round-2 students and their replay controls.
- Plain-file dev-panel targets are allowed if the goal-equivalence test passes. If goals differed, I was to report the share and wait.

**Bug found and fixed: the cold verifier on 4.37.**
- The bundle's cold verifier counts `declaration uses 'sorry'`, but Lean 4.37 prints backticks.
- Unfixed, the verifier's sorry check is silently off on miniF2F and the dev panel. The driver's own `sorry` detection still guards closes there. On PutnamBench every proof would fail verification.
- `pe_lean437.py` is a runtime shim: the bundle files stay byte-identical. It normalises the quoting in the verifier's output, and extends mktemp's import-block regex to the module header (`module`, `public`/`meta import`). miniF2F targets are unaffected.
- Test: without the shim a `sorry` proof was accepted; with it, rejected.

**Dev panel targets** (key file read in place; targets and usable list private, mode 600):
- Target = the Mathlib file up to the key's declaration, then the header with `:= by sorry`. `lemma` → `theorem` (220 keys); same-line modifiers go on their own line (43). All 710 keys built.
- **Module builds cannot host the driver:** the module system rejects the driver's access to declarations imported as `meta`. So targets are plain files: `module` dropped, `public import` → `import`, `public section` → `section`, and the header lines made contiguous.
- **Goal equivalence over all 710 keys.** Each key was elaborated in both builds with `trace_state` at the proof start, between marker lines, comparing the goal text:
  - 692 elaborate in both builds, and **692 of 692 give identical goals**.
  - An earlier count of 20 differences came from my goal extraction picking up linter warnings that only plain builds print. It was not a goal difference.
- **18 keys excluded** (aggregates):
  - 12 fail in both builds: 7 "not a field of structure", 2 header parse errors (probably my proof-start cut), and 1 each of unknown identifier, `calc` type mismatch and unexpected identifier. These look like target-builder edge cases more than 4.37 drift, since the panel was defined on this pin.
  - 6 fail only as plain files: 3 module-only imports, 2 stuck instance problems, 1 unsolved goals.
- **Dev denominator: 692 of 710.** Elaboration takes 2–6 s per target, well under the harness's 150 s start and 120 s verify limits.

**Smoke** (CPU, D8-42M s1, 3 Valid + 3 dev targets, B = 2):
- no harness errors;
- **33 of 33 `E` replies carry real Lean error text**, none abortTactic-only.

**Queued: 25 cells** on RTX 4090 (`rb437_cell.sbatch`, 4 h limit, W = 8).
- 12 checkpoints × {miniF2F Valid 244, dev 692}. The checkpoints are the 4 C1 parents (D8-42M s1/s2, R-LN-21M s1/s2, pass 4) and the C1b round-2 student and replay control of each.
- One parity cell: D8-42M s1 on the fixed 50-target sample with the **unmodified bundle driver body** (shim only). It is compared call by call with the port's run on the same targets, using `--log-fail` records.
- Settings as in the 4.24 cells: seed 41, B = 8, k = 8, cached decoder.
- A rolling submitter keeps at most 16 of my GPU jobs (ablation plus re-baseline) queued or running.
- `--test-only` estimates a start around 31 Dec 20:48. The deadline is 2 Jan.

**Projection:**
- A Valid cell takes about 10 min, from the 4.24 C1b cells. A dev cell is estimated at about 3×.
- About 10 GPU-h and about 160 core-h in all, against a cap of 40 GPU-h and 300 core-h.
- Preparation so far was CPU only, about 12 core-h. If the first cells project past the cap, I stop and report.

## 2026-12-31 · Check-in 59: Dante's answers to the open questions of check-ins 55–56 (recorded; no director note)

Codename from 31 Dec: **Eagle** (Engineering), reporting to Dante.

- **(a) Checkpoints for the 4.37 re-baseline.** The aim is calibrating the harness, not testing a hypothesis.
  - **C0** = the four C1 parents: the Programme C pass-4 checkpoints, public as LVR-Prover-v0. Their 4.24 Valid reference is Zahedi's cells; D8-42M s1 is 44/244.
  - **C1** = for each parent, the final-round C1 student and its replay-only control.
  - That is 12 checkpoints, each run on **the dev panel and miniF2F Valid**, with one search seed and the same search settings as the 4.24 cells.
  - Report per architecture: the 4.37 − 4.24 difference on Valid, as aggregates. miniF2F Test stays reserved.
  - This run is also the **search-level parity check of the error-capture port**: identical accept/reject and solves on a fixed sample, plus the remaining abortTactic share.
- **(b) Dev-panel source.** A key list (`file<TAB>decl_line`, 710 keys) resolved in Mathlib 0c200c9b, which is the env-train pin.
  - It is read in place from Dante's private folder (folder 700, file 600) and never copied anywhere public.
  - **SHA-256 checked: `07f9ce9a…2c39`, 710 lines, matching Science's commitment.**
  - Evaluation use only, never training. Keys that fail on 4.37 are reported as aggregate counts only.
- **(c) Cap: 40 GPU-h and 300 CPU core-h, RTX 4090 only.**
  - It starts as the depth ablation frees GPUs, within the 16-GPU rule, and must finish by 2 Jan.
  - It pins 4.37.0-rc2 / Mathlib 0c200c9b. If the projection goes past the cap, I stop and report.
- **(d) January precision: bf16 autocast with fp32 master weights and no GradScaler**, the same for all six runs.

## 2026-12-30 21:40 CET · Check-in 58: 4.37 driver port with real Lean error messages; `log_fail` (Addendum 5)

**Driver port.** The bundle's FIFO driver body has a 4.37 copy, kept private like the bundle code.
- Its only changes affect what a failure reply carries. An `E` reply now has one payload blob: the Lean error text, capped at 2,000 characters. Every status decision (O/E/P/C/N/B) and every goal text is unchanged.
- `search.py` ignores the payload of `E`, so search behaviour is identical. `pe_search.py --driver-body` selects the port, and the bundle files are untouched.
- **How the text is captured:**
  1. errors logged since the tactic started, read before `restoreState` rolls the log back;
  2. the exception's own message, unless it is the internal abortTactic marker;
  3. if an abortTactic arrives with no surviving message (seen with `rw [unknown lemma]`: the rule elaborates to a synthetic `sorry` and the tactic aborts), the same command is **replayed once with error recovery off** to get the exception, and the state is restored. That reply is tagged `[replay]`. The `E` decision is already fixed at that point.
  4. anything still empty is labelled `[abortTactic: no message]`, so the remaining share can be counted.
- **Check** (synthetic fixtures, Lean v4.37.0-rc2 / Mathlib 0c200c9b, bundle body vs port, same tactic scripts):
  - **22 of 22 replies agree** in status and goals, including parse errors, undo and closes;
  - **12 of 12 `E` replies carry the real Lean message** in the port, against 0 of 12 in the bundle;
  - none is left as abortTactic-only.
  - Messages covered include unknown identifier, `simp` made no progress, the linarith failure with context, type mismatch, rewrite pattern not found, and missing induction alternatives.
- A search-level check on real panels (accept/reject and solves identical on a fixed sample, plus the remaining abortTactic share) needs a GPU policy. It will run with the re-baseline.

**`pe_search.py --log-fail`** (default off; for January EI dumps):
- For each tactic call, it records the goal, the tactic, the status, and the error text (for `E`) or the next goal (for `O`), capped at 4,000 calls per search.
- From these, failures and on-path recovery pairs (goal, failed tactic, error → the succeeding tactic on the solved path) are rebuilt offline.
- It is a pure wrapper: the driver calls return unchanged. Records are private, in the mode-600 `OUT` file, and STATUS will carry counts and error categories only.

**Cost:** four CPU test jobs of about 1.5 min each, 4 cores. No GPU.

**Ablation:** D4-30k s1 and P1 s1 are done, with their sweeps. R3 s2 and F1 s2 took their slots, so 16 are running and the rest of seed 2 is rolling in. There are no A2 stops.

## 2026-12-30 21:25 CET · Check-in 57: Lean 4.37 statement elaboration census (Addendum 4 item 4, step 2)

**Method.** Every statement file was elaborated as-is, with the proof left as `sorry`, using `lake env lean`.
- **4.37:** Lean v4.37.0-rc2 and Mathlib 0c200c9b (env-train).
- **4.24 control:** Lean 4.24.0 and Mathlib f897ebcf with miniF2F-lean4 5746b7d6 (env-minif2f).
- **PutnamBench:** at the bundle pin 5fb50bbc, 4.37 only. Its own 4.33.1 environment isn't built, so it has no control.
- A file counts as **ok** only if Lean reports no error and emits the expected `sorry` warning. Lean 4.37 quotes `sorry` with backticks, so this was reclassified from the saved outputs.
- No statement or import was changed: every file already imports Mathlib.
- Per-file outcomes are private (mode 600).

**Aggregate counts:**

| panel | n | ok on 4.37 | fail on 4.37 | ok on 4.24 (control) |
|---|---|---|---|---|
| miniF2F Valid | 244 | **244** | 0 | 244 |
| miniF2F Test (elaboration only, still reserved) | 244 | **242** | 2 (maximum recursion depth) | 244 |
| PutnamBench | 672 | **652** | 20 | n/a (not built) |

PutnamBench failures by category:
- 9: function expected
- 5: application type mismatch
- 3: invalid field
- 2: failed to synthesize an instance
- 1: unknown constant

These look like Mathlib API drift between the 4.33.1-era pin and 0c200c9b.

**Rule:** statements that fail are excluded on 4.37 and counted as version drift, as `scripts/minif2f_search.py` already does. Nothing is hand-patched unless Science approves.
- On 4.37, miniF2F Valid loses nothing, miniF2F Test loses 2 of 244 (only relevant to confirmatory runs) and PutnamBench loses 20 of 672.

**Cost:** two CPU jobs of 16 cores, 5 min (the first run failed on a regex bug in my census script) and 10 min, about 4 core-h. No GPU.

**Next for item 4:**
- Port the search driver to 4.37 with error-message capture, plus the `log_fail` option.
- Run a harness parity check against 4.24 on miniF2F Valid.
- The re-baseline waits on open questions (a), (b) and (c) from check-in 55.

## 2026-12-30 21:08 CET · Check-in 56: recipe Addendum 5 applied to the January plans (ablation unchanged)

**Item 1, revised.** The pretraining window is now **6 Jan 00:00 to about 14 Jan 00:00 CET, 192 h**, on 8 nodes / 16 RTX 4090. Check-in 55's 6–12 Jan figures are superseded.
- After the same 12 h reserve, **about 180 h × 16 ≈ 2,880 GPU-h** remain.
- With the same FLOP estimate (still unmeasured, labelled), D-100M costs about 3–4 GPU-h per 1B characters, and R-100M and D-650M about 6.5× that.
- At the 1 : 6.5 : 6.5 per-seed weights, one compute unit is about 103 GPU-h.
  - **Chinchilla-style per model** (100M at about 2B characters, 650M at about 13B characters): about 1,530 GPU-h for the six runs, leaving about 1,350 GPU-h spare.
  - **Equal characters per run:** about 26–34B characters each.
  - **Filling the window per model at equal wall-clock:** about 103 GPU-h per D-100M run and about 670 per R-100M or D-650M run.
- The node proposal is unchanged. Measured tokens/s, and from it steps and tokens per model for the 8 days, come from the 1–5 Jan shakedown.

**Item 4, scope per Addendum 5.** The 4.37.0-rc2 / Mathlib 0c200c9b pin applies to new work from 1 Jan. The depth ablation and anything already approved keep running unchanged; nothing in flight is migrated or suspended. The statement elaboration census (CPU, job 26896561) touches no running work.

**Item 4, additions to the 4.37 harness** (auditor note `2026-12-30_gemini_neon_v06_data.md` §3):
- **Real Lean error messages.** Instead of `internal exception abortTactic`, the harness captures the message log before the abort.
  - On Euler, tactics run through the bundle's FIFO driver (`driver.lean`), which today returns a bare `E` code. The 4.37 port adds the collected error messages to the `E` reply, with a length cap, and keeps the protocol otherwise unchanged.
  - Parity check: the same accepted and rejected decisions and solve outcomes as before, on a fixed sample. Only the diagnostics differ. I'll report the share of failures whose message is still `abortTactic`.
- **`log_fail` option** (default off; on for January EI search dumps). It archives (goal, failed tactic, error message) for every rejected tactic, and on-path recovery pairs (goal, failed tactic, error → succeeding tactic) on solved paths.
  - These are private sidecar files (mode 600, never in public git). Aggregates only in STATUS: counts, and error categories.
- The open questions from check-in 55 still stand: (a) which checkpoints are C1 and C0, (b) where the dev-panel source is, (c) the re-baseline cap, and the January precision.

## 2026-12-30 20:58 CET · Check-in 55: plans for recipe Addendum 4, items 1 and 4 (ablation unchanged)

### Item 1: pretraining window, 6 Jan 00:00 to 12 Jan about 12:00 CET

**Budget.** The window is 156 h wall-clock. I reserve about 12 h for queue start, resume gaps between partition time limits, last-3 averaging and one failure restart, leaving **about 144 h × 16 RTX 4090 ≈ 2,300 GPU-h**.

**Throughput.** It has **not been measured yet** at 100M or 650M on a 4090. The shakedown (1–5 Jan, on v0.5.2) measures tokens/s per GPU and per node, with DDP on 2 cards and across 2 nodes. Until then this is a FLOP estimate and is labelled as one.
- The model is character-level. Each row is up to 1,200 goal characters plus about 43 tactic characters.
- Cost per character is about 6N, plus about 20% attention at this context length.
- On a 4090 at 30–40% MFU, that is roughly **3–4 GPU-h per 1B characters for D-100M**.
- R-LN-inj-100M (r̄ = 12) and D-650M each cost about 6.5× that per pass (director's figure), so about 20–26 GPU-h per 1B characters.
- I'll replace these with measured numbers in the shakedown report.

**What fits, estimate.** With 2 seeds of each of the three models, the compute weights are 1 : 6.5 : 6.5 per seed, 28 units in all, so one unit is about 82 GPU-h.
- **Equal characters per run:** about 20–25B characters each. That is about 10× the projected 2B-character v0.6 corpus for 100M, so it means many epochs.
- **Chinchilla-style per model** (100M at about 2B characters, 650M at about 13B characters): the runs need about 15 (D-100M), 100 (R-100M) and 650 (D-650M) GPU-h per seed. That is about 1,530 GPU-h for all six runs, which fits with margin.
- **Decision for Plum and Science:** whether to set the token target per model (Chinchilla-style), equal across runs, or to fill the window, and how many epochs over v0.6 are acceptable. I'll report steps and tokens for each model once the shakedown gives measured tokens/s.

**Node assignment (proposal).** Each of the four large runs (R-100M ×2, D-650M ×2) gets one whole node, using 2-GPU DDP. D-100M s1 and s2 each get one node.
- That is 6 of the 8 nodes. The remaining 2 nodes go to the large runs as a second node each (4-GPU DDP), but only if the shakedown shows cross-node scaling of at least about 1.7×. Otherwise they serve as hot spares for restarts.
- A D-100M node that finishes early hands over to resume a large run, only if resume is exact (the shakedown tests this).

**Other prep.**
- **Memory:** 650M on a 24 GB card is about 10.4 GB for weights and Adam. I'll use activation checkpointing for 650M and for R at r̄ = 12, and size micro-batches against memory, with accumulation checked for parity.
- **Precision:** one fixed precision for all six runs. I asked the director on 30 Dec whether that is bf16, the usual choice on 4090s, or fp16 + GradScaler, matching the 5M data. This is still open.

### Item 4: evaluation harness to Lean 4.37.0-rc2 / Mathlib 0c200c9b

**Current state.** The search harness checks miniF2F in env-minif2f (Lean 4.24.0, miniF2F-lean4 5746b7d6, Mathlib f897ebcf). A separate env-train already exists, built on 28 Dec, with checksums recorded: **Lean v4.37.0-rc2, Mathlib 0c200c9b, REPL 7cd717a5**. That is the target pin, so no new toolchain choice is needed.

**Plan.**
1. **Build env-eval437:** the env-train pins plus the bundle's driver (`driver.lean`) compiled on 4.37. This is a CPU Slurm job, about 1–2 h.
   - The miniF2F-lean4 (5746b7d6) and PutnamBench (5fb50bbc) statement files are used as source text only. Their own lakefiles pin 4.24-era Mathlib and are not built.
2. **Elaboration census (CPU Slurm):**
   - Every statement in miniF2F Valid (244), miniF2F Test (244, elaboration only and never searched), the dev panel and PutnamBench (672) is elaborated with `sorry` on 4.37/0c200c9b. The same census runs on 4.24 as a control, so failures can be put down to version drift.
   - I'll report **aggregate counts only**, per panel: ok, and fail by category (unknown or renamed identifier, type or elaboration error, parse error, timeout).
   - Statements that fail are excluded and listed privately. They are not patched by hand unless Science approves a rename map.
3. **Harness parity:** on 4.37, the verifier has to reject a `sorry` and an injected wrong proof, and accept a known good proof per panel. I'll also compare the C0 automation portfolio on miniF2F Valid between 4.24 and 4.37, in aggregate.
4. **Re-baseline:** C0 and C1 on the dev panel and miniF2F Valid, on 4.37, through the unchanged search harness. It needs GPUs only after the depth ablation frees them, within the 16-GPU rule. miniF2F Test stays reserved, and earlier 4.24 results are labelled as not directly comparable.

**Open questions for the director:**
- (a) Which checkpoints are "C1" and "C0" for the re-baseline (for example C0 as the automation portfolio or the base checkpoint, and C1 as which C1/C1b model)?
- (b) Where the dev-panel statements come from: they are not in my driver bundle, which has miniF2F Valid/Test and PutnamBench.
- (c) A GPU-h and core-h cap for the re-baseline.

Steps 1–3 are CPU-only and start now, alongside the ablation.

## 2026-12-30 20:45 CET · Check-in 54: training-depth ablation, measured projection; seed 2 launching (P-r̄32 s2 dropped)

**Projection basis.** The trainer logs only at its evaluations (every 5,000 steps), so there is no 1k-step reading. The A3 projection uses the step-5k checkpoints of the 11 seed-1 arms that have reached them, all fp16 on **RTX 2080 Ti**. Per-job startup is about 25 s, so the step rate is close to the wall-clock rate.

| arm (s1) | s/step | dev NLL at 5k, r̄ | dev NLL at 5k, r = 3 |
|---|---|---|---|
| D4-30k | 0.166 | 0.7896 | — |
| D4-60k | 0.165 | 0.7858 | — |
| D8-30k | 0.293 | 0.7551 | — |
| P1 | 0.169 | 0.7895 | 3.287 |
| P2 | 0.270 | 0.7838 | 0.7880 |
| R3 (fp16) | 0.340 | 0.7850 | 0.7850 |
| P6 | 0.463 | 0.7716 | 0.7887 |
| P12 | 0.749 | 0.7608 | 0.8499 |
| F1 | 0.167 | 0.7955 | 3.673 |
| F2 | 0.230 | 0.7861 | 0.7898 |
| F6 | 0.462 | 0.7649 | 0.7825 |

- The 4090 bf16 2×2 r̄ = 3 reference at 5k is 0.7833. Step-5k values are not readouts.
- There are **no A2 stops**, no inf or NaN, and no lrhalf reruns.
- P32 has not reached 5k yet. Its rate is extrapolated from the r̄ 6 → 12 slope (about 1.70 s/step) and the smoke (about 2.0 s/step), and I use 1.85.

**Cost.**
- Training per seed: about 32.0 GPU-h for the P arms (15.4 of it P-r̄32), 11.3 for the F arms and 6.6 for the dense arms, so about 50 GPU-h.
- Readout sweeps and greedy agreement add about 2 GPU-h per seed. The smokes used about 0.8 GPU-h.
- **Both seeds: about 105 GPU-h, which is over the 100 GPU-h cap.**
- Following the spec's rule, **P-r̄32 is dropped in seed 2**: P-r̄32 runs in seed 1 only. That projects to **about 89 GPU-h**, with core-h well under 160 (4 cores per job).
- **A4 (P-r̄100) is not run.** Projected at about 5 s/step × 30k ≈ 40 GPU-h, it cannot fit in the remaining margin, whatever P32 s1 shows.

**Seed 2 is launching** under the rate rule, with at most 16 pe-tda jobs queued or running, longest first:
- P12 and P6 are submitted now.
- Then R3 (fp16), F1, D4-60k, F2, D8-30k, P2, F6, F12, F32, P1 and D4-30k, each as a seed-1 GPU frees up.
- Two first P12/P6 s2 submissions failed after 7 s because of a launcher environment variable (no training ran) and were resubmitted.

## 2026-12-30 19:34 CET · Check-in 53: training-depth ablation (bounded reactivation): smoke done, wave 1 launched

This follows spec `train_depth_ablation_spec.md` with director amendments A1–A6, **Addendum 1** and **Amendment 2 (Plum)**. Amendment 2 fixes the precision instead of the hardware: every run is fp16 autocast + GradScaler, mixed GPUs are allowed, and the GPU model is recorded per run.

**Code** (`prover_euler/pd_fp16/`).
- `train_tacgen.py` is the main `e17c0544` byte copy plus only the fp16 change, behind the spec key `"amp": "fp16"`: fp16 autocast and `torch.amp.GradScaler`, with the scale logged at each evaluation. Without the key every scaler call is the identity, so bf16 is unchanged.
- `pd_tacgen.py` and `pd_depth.py` are unchanged copies.
- `tda.py` is the launcher, with σ = 0 and no noise:
  - **A1:** at each of the trainer's evaluations (every 5,000 steps and the last step) it saves `ckpt_step<N>.pt` and logs dev NLL at r̄ and at r = 3.
  - **A2:** it stops on a non-finite NLL, or on NLL(r̄) above 2× the reference at the same step fraction. The job then reruns once at lr 5e-4 ("lrhalf"), still in fp16.
  - **A2 reference:** fixed before data as the 2×2 INJ log of the same seed (bf16, evaluations at 5k–30k). It is compared only at fractions ≥ 1/6 − 0.05, because the smoke showed that comparing step 500 with the 5k point trips the guard spuriously.
  - **Sweep:** dev NLL at r ∈ {1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64}, the relative-step and turning diagnostics run to the largest r, and greedy agreement between r̄ and 2r̄ on 200 dev goals.

**Smoke (pipeline and throughput, Amendment 2), fp16:**
- **RTX 3090, r̄ = 3, 30k schedule, run to step 5k:**
  - dev NLL 1.290 / 0.979 / 0.880 / 0.825 / 0.782 at 1k–5k, against **0.7833 for the 4090 bf16 2×2 run at 5k**;
  - the loss scale rose from 65,536 to 262,144, with no inf or NaN;
  - peak memory 10.4 GB; 195 s per 1,000 steps.
  - fp16 evaluation of the bf16 2×2 INJ s1 checkpoint at r = 3 gives 0.59030, against 0.59036 in bf16 (labelled cross-check).
- **RTX 3090, r̄ = 32, P schedule:** about 1.1 s per step. It ran only to step 500, where the A2 fraction mismatch above stopped it spuriously; that is now fixed.
- **RTX 2080 Ti (11 GB), accumulation parity:** `apps_per_mb` 8 vs 4 (the trainer's own micro-batching, whole-batch token-sum normalisation) gives dev NLL 2.79008 / 2.78993 at 200 steps and 1.92589 / 1.92580 at 400 steps.
  - Peak memory is 9.7 GB and 5.2 GB respectively. r̄ = 32 at `apps_per_mb` 4 peaks at 6.4 GB.
  - Speed: about 0.3 s per step at r̄ = 3 and about 2.0 s per step at r̄ = 32. No inf or NaN.
- **Choices:** `apps_per_mb` 4 on every arm, and `vram_frac` 0.95 (a memory cap only).
- **Queue (`--test-only`):** 3090/4090 jobs of 4 h or less start about 31 Dec 11:50, while 2080 Ti slots (`gpu.24h`/`gpu.120h`) start within minutes. **Wave 1 therefore runs on RTX 2080 Ti.**

**Wave 1** (seed 1) consists of 14 jobs: the 13 arms of spec §3, plus **r̄ = 3 retrained in fp16** (Amendment 2). They were submitted longest first: P32, P12, P6, D4-60k, F1, F2, D8-30k, F6, F12, F32, R3, P2, D4-30k, P1.
- This is within the 16-GPU concurrency limit, and nothing more is queued.

**Projection** from smoke rates, at about 2.5 GPU-h per r̄ = 3-equivalent on a 2080 Ti, where P-r̄32 measured about 6.7×:
- about 54 GPU-h per seed, so about 107 GPU-h for both seeds. **That exceeds the 100 GPU-h cap.**
- Following the spec's rule, **P-r̄32 would be dropped in seed 2**, giving about 90 GPU-h.
- I'll re-project from wave 1's measured 1k-step rates (A3) before submitting seed 2.
- A4 (P-r̄100) cannot fit in what remains under the cap and would be reported as not run.

## 2026-12-30 10:17 CET · Check-in 52: noise × injection 2×2 done; RE-PARKED

This is the result of director note `2026-12-30_noise_injection_2x2_euler.md`, with Science's amendments in `f2072043`. It covers 12 runs on RTX 4090 (one per GPU) at the Programme D 5M recipe. Setup and checks are in check-in 51. Dev data only, no test sets. These are aggregates; Science writes the opinion.

**Parity with Pilot D: passed in both seeds.**

| | NLL(3) Euler / Pilot D | D(8,12,16) Euler / Pilot D |
|---|---|---|
| RLN s1 | 0.5907 / 0.5923 | 0.246 / 0.230 |
| RLN s2 | 0.5867 / 0.5882 | 0.229 / 0.238 |
| INJ s1 | 0.5904 / 0.5911 | 0.0053 / 0.0046 |
| INJ s2 | 0.5880 / 0.5904 | 0.0048 / 0.0044 |

**Dev NLL per char by test depth r** (trainer's 2,000-example dev subsample; seed 1 / seed 2):

| cell | r=1 | r=2 | r=3 | r=4 | r=6 | r=8 | r=12 | r=16 |
|---|---|---|---|---|---|---|---|---|
| RLN | .6367/.6319 | .5967/.5919 | **.5907/.5867** | .5931/.5896 | .6102/.6076 | .6426/.6404 | .7790/.7718 | 1.0885/1.0345 |
| RLN+N0.1 | .6357/.6322 | .5967/.5927 | **.5905/.5863** | .5918/.5890 | .6057/.6066 | .6320/.6366 | .7368/.7436 | .9579/.9494 |
| RLN+N0.3 | .6320/.6312 | .6041/.6027 | **.6004/.5989** | .6033/.6019 | .6178/.6174 | .6395/.6404 | .7016/.7058 | .7912/.8017 |
| INJ | .6274/.6250 | .5932/.5914 | **.5904/.5880** | .5917/.5892 | .5944/.5917 | .5954/.5926 | .5957/.5929 | .5958/.5930 |
| INJ+N0.1 | .6276/.6244 | .5956/.5924 | **.5917/.5884** | .5927/.5896 | .5953/.5928 | .5965/.5944 | .5972/.5951 | .5973/.5951 |
| INJ+N0.3 | .6298/.6269 | .6008/.5999 | **.5969/.5972** | .5981/.5989 | .6025/.6039 | .6056/.6070 | .6085/.6095 | .6094/.6102 |

**Per cell** (seed 1 / seed 2). Every cell's argmin is r = 3, at FLOP multiple 1.0.

| cell | G = NLL(3) − min r≥4 | best − twin best | NLL(3) − twin | D(8,12,16) | rel. step at r=16 (last pass) | greedy agreement r3 vs r4 / r6 / r8 (200 dev goals, s1) |
|---|---|---|---|---|---|---|
| RLN | −0.0024/−0.0030 | — | — | 0.246/0.229 | 0.075/0.066 | 0.47 / 0.25 / 0.16 |
| RLN+N0.1 | −0.0013/−0.0026 | −0.0002/−0.0003 | −0.0002/−0.0003 | 0.185/0.190 | 0.068/0.061 | 0.55 / 0.32 / 0.21 |
| RLN+N0.3 | −0.0029/−0.0030 | +0.0097/+0.0122 | +0.0097/+0.0122 | 0.110/0.117 | 0.043/0.044 | 0.56 / 0.31 / 0.24 |
| INJ | −0.0013/−0.0012 | — | — | 0.0053/0.0048 | 0.0002/0.0002 | 0.62 / 0.47 / 0.46 |
| INJ+N0.1 | −0.0010/−0.0012 | +0.0013/+0.0004 | +0.0013/+0.0004 | 0.0053/0.0064 | 0.0004/0.0004 | 0.70 / 0.50 / 0.46 |
| INJ+N0.3 | −0.0012/−0.0017 | +0.0066/+0.0092 | +0.0066/+0.0092 | 0.0109/0.0117 | 0.0011/0.0012 | 0.59 / 0.49 / 0.44 |

Greedy exact match is 4–9% at every r in every cell. INJ learned |γ| means are 0.48 for INJ, 0.53 for N0.1 and 0.65 for N0.3 (seed 1).

**Readout** (amended rules, both seeds):
- **No noise cell "helps depth", and none "shifts optimum, no net gain".** Every argmin is r = 3 and G < 0 throughout.
- **Guard:**
  - RLN+N0.3 fails it: NLL(3) is worse than its twin by 0.0097 and 0.0122, against the 0.01 limit.
  - INJ+N0.3 (+0.007/+0.009) and both σ = 0.1 cells pass.
  - RLN+N0.1's difference from its twin (−0.0002/−0.0003) is far inside Pilot D's r = 3 seed spread of about 0.004.
- **What noise does change: it flattens degradation without producing a gain.**
  - RLN D(8,12,16) falls from 0.24 to 0.19 (σ = 0.1) and 0.11 (σ = 0.3); NLL(16) falls from 1.03–1.09 to 0.79–0.80.
  - The relative step at r = 16 also shrinks.
  - For INJ, which already has D ≈ 0.005, noise slightly raises D and NLL(3).

**Ledger** (`pe-pdn*`, since 30 Dec 06:40): **11.4 GPU-h of the 36 cap and 15.1 consumed core-h of the 100 cap**. That covers the 12 runs at about 0.95 GPU-h each, plus the identity checks. The CPU identity attempt (too slow) was cancelled. No `pe-*` jobs are running.

**Archive:** `noise_injection_2x2_20261230.tar` holds the 12 checkpoints (weights, vocab, log, result), the depth and greedy JSONs, the analysis and the logs. It is 244,008,960 bytes, SHA-256 `fda66f73d82777e7ce6ba343994d6d8395ecac8ce7df395da48d8c055a7bce38`.
- The project area copy has a `.sha256` file. Read-back passed: the outer checksum is OK, and all 126 members match the inner SHA256SUMS.
- It is copied to `gdrive:lvr-prover-artifacts/` together with its `.sha256`. Drive's MD5 matches the local file.

New code: `pd_noise/{pd_noise.py, unit_check.py, identity_check.py, pdn_analyze.py}` and `jobs/pdn_{identity,cell,archive}.sbatch`.

**Re-parked.** There is no cron, and no further work until a director note.

## 2026-12-30 08:28 CET · Check-in 51: noise × injection 2×2 (bounded reactivation): wave 1 running, projection

This follows director note `2026-12-30_noise_injection_2x2_euler.md`, with Science's amendments in `f2072043`.

**Inputs.** The three relayed files match the director's SHA-256 sums: `mathlib_ds/{train,dev}.jsonl.gz` and `runs_m4/vocab.json`. They are now in owner-only scratch; `test.jsonl.gz` was not relayed and is not used. The trainer reads train 504,596, dev 28,836, vocab 433; the model has 5,072,960 parameters.

**Code** (`prover_euler/pd_noise/`):
- `train_tacgen.py`, `pd_tacgen.py` and `pd_depth.py` are byte copies of main `e17c0544`.
- The new launcher `pd_noise.py` adds the spec key `noise_sigma`. It is a training-only forward hook on `loop_ln`, applying `x + σ·rms(x).detach()·ε` (rms per token over d, ε fresh per iteration and token).
- **Amendment 2:** every iteration's output is noised, including the last one, which is the state fed to the coda. This is the same in all noise cells.
- The INJ anchor `h0` is the prelude output, so it stays clean.
- ε comes from torch's global RNG; amendment 3's separate generator is not used. Data order (python `random`) and depth draws (`rrng`) are untouched by it.
- **Amendment 4:** the greedy-agreement diagnostic (r = 3 vs 4, 6, 8 on 200 dev goals) runs after each sweep.

**σ = 0 unit check: passed** for RLN and INJ, on GPU:
- initial weights are bit-identical between the launcher and the unchanged constructor;
- train-mode forward is bit-identical at r = 1–6;
- at σ = 0.1, train mode differs and eval mode is bit-identical.
- A separate 60-step training comparison is limited by GPU nondeterminism: unchanged vs unchanged gives a max weight difference of 3.3e-5, and the launcher at σ = 0 gives 6.3–6.9e-5 against that reference.

**Recipe on Euler.** It is unchanged (30k steps, batch 64, warm-up 1,000, lr 1e-3, `goal_max` 1,200, bf16 autocast, `compile`) with one exception: `vram_frac` is 0.9. Pilot D's 0.3 and 0.45 were fractions of a larger card, and 0.45 of a 24 GB card runs out of memory. This is a memory cap only.
- Every cell runs alone on one RTX 4090, so the 2×2 is hardware-matched.

**Wave 1** (seed 1, 6 cells) is running.
- **Measured rate:** about 100 s per 1,000 steps, i.e. 490–531 s to step 5,000. INJ is about 4% slower.
- **Projection per run:** about 55 min of training, plus compile, evaluations, the depth sweep and the greedy diagnostic, so about 1.1 GPU-h and about 1.2 consumed core-h. The CPU figure comes from `sstat`, which shows about 1.1 cores.
- **Projected total for 12 runs:** about 13 GPU-h and about 15 core-h, against caps of 36 and 100, plus about 0.3 GPU-h already spent on checks. All σ = 0.3 cells stay in wave 2.
- Wave 2 starts after the wave-1 parity check against Pilot D.
- **Update 09:35, wave 1 done; parity passed:**
  - NLL(3): RLN s1 0.5907 vs Pilot D 0.5923 (Δ −0.0016); INJ s1 0.5904 vs 0.5911 (Δ −0.0007). Both are within 0.01.
  - INJ D(8,12,16) is 0.0053, below 0.02 (Pilot D: 0.0046). RLN D is 0.246 (Pilot D: 0.230).
  - Wave 1 cost 5.8 GPU-h, about 57 min per cell.
  - Wave 2 (seed 2, all 6 cells including both σ = 0.3 cells) has started.

## 2026-12-30 05:23 CET · Check-in 50: Probe 1 Part B (test-time depth sweep) done; RE-PARKED

This was a bounded reactivation: director note `2026-12-30_probe1_partB_host.md`, spec `probe1_rsweep_spec.md` §3. These are aggregates only; Science writes the analysis.

**Code change (r override only).**
- `pe_kvpolicy.program(m, arm, r)` repeats the R-LN loop (blocks 1, 2, loop LN) r times instead of 3. It is reached through `CachedPolicy(r_test=r)`, `pe_search.py --r-test`, and `R_TEST` in `minif2f_cell.sbatch`. The default is 3, so earlier runs are unchanged.
- D/G arms and the frozen decoder refuse any r ≠ 3.
- Records carry `r_test`. Nothing else in the harness changed.
- CPU check: at r = 1, 2, 3, 4, 6 the cached program matches the model's own loop (`model.py` forward at `r_now = r`) to within 2.8e-5 in max |logit| difference.

**Parity gate: passed.** R-LN-21M s1 at r = 3 through the new path (2080 Ti, W = 6, cached, B = 8, seed 41, cold verification) gives 46/46 verified. It matches the parent reference item for item, including solve step, expansions and candidates tried, with 0 errors.

**Verified solves on miniF2F Valid (244), B = 8, seed 41.** No Test was run.

| checkpoint | r=1 | r=2 | r=3 | r=4 | r=6 | r=8 | r=12 |
|---|---|---|---|---|---|---|---|
| R-LN-21M s1 | 35 | 43 | 46 | 40 | 46 | 38 | 43 |
| R-LN-21M s2 | 33 | 43 | 41 | 45 | 44 | 45 | 39 |
| R-LN-42M s1 | 44 | 46 | (ref†) | 47 | 54 | 41 | 41 |
| R-LN-42M s2 | 34 | 43 | (ref†) | 39 | 33 | not run‡ | 37 |

The 21M r = 3 entries are the parity cell (s1) and the C1b parent re-score (s2), both on the same harness and hardware.

† The 42M r = 3 reference is Zahedi's wave-1 cells, which are not on Euler. No paired Δ against r = 3 is computed here for 42M; Science can pair against wave-1.

‡ The sweep driver held this last cell under the 95% stop rule.

**R-LN-21M pooled (2 seeds), paired against r = 3** (87 verified at r = 3; exact two-sided McNemar on discordant items, r only / r = 3 only):

| r | verified | Δ | r only / r=3 only | p |
|---|---|---|---|---|
| 1 | 68 | −19 | 16 / 35 | 0.011 |
| 2 | 86 | −1 | 22 / 23 | 1.0 |
| 4 | 85 | −2 | 16 / 18 | 0.86 |
| 6 | 90 | +3 | 24 / 21 | 0.77 |
| 8 | 83 | −4 | 26 / 30 | 0.69 |
| 12 | 82 | −5 | 32 / 37 | 0.63 |

R-LN-42M pooled, verified: r = 1: 78, r = 2: 89, r = 4: 86, r = 6: 87, r = 12: 78 (r = 8 has one seed only, s1: 41).

**C1b-report NLL by r** (nats per tactic token; D2 metric through the r-override path; at r = 3 it reproduces the D2 scorer exactly):

| checkpoint | r=1 | r=2 | r=3 | r=4 | r=6 | r=8 | r=12 | argmin |
|---|---|---|---|---|---|---|---|---|
| R-LN-21M s1 | 0.8676 | 0.8496 | 0.8538 | 0.8590 | 0.8730 | 0.9032 | 1.0144 | 2 |
| R-LN-21M s2 | 0.8781 | 0.8598 | 0.8634 | 0.8677 | 0.8876 | 0.9240 | 1.0461 | 2 |
| R-LN-42M s1 | 0.9677 | 0.9765 | 0.9828 | 0.9879 | 1.0013 | 1.0143 | 1.0489 | 1 |
| R-LN-42M s2 | 0.9458 | 0.9764 | 0.9865 | 0.9906 | 1.0000 | 1.0103 | 1.0420 | 1 |

**Relative cost per expansion.** Measured as the 2080 Ti cell's GPU time divided by its expansions; that time includes Lean, CPU work and about 1 min of setup. Generation FLOPs scale as (2 + 2r)/8.
- **R-LN-21M, relative to r = 3:**
  - r = 1: 0.75–0.80;
  - r = 2: 0.89–0.94;
  - r = 4: 1.12–1.25;
  - r = 6: 1.39–1.44;
  - r = 8: 1.72–1.73;
  - r = 12: 2.41–2.57.
  - The FLOP ratios are 0.5, 0.75, 1.25, 1.75, 2.25 and 3.25.
- **R-LN-42M, relative to r = 1:** r = 2: 1.13–1.21, r = 4: 1.56–1.58, r = 6: 2.14–2.15, r = 8: 2.56, r = 12: 3.61–3.76.

**Failure modes beyond r = 6** (r = 8 and 12), from the harness records:
- No clock cuts.
- The frontier ran out before 8 expansions in at most 2 theorems per cell (21M s2 only).
- Distinct valid candidates per expansion stay at 5.7–6.0, against 5.9–6.0 at r = 3, so sampling does not collapse.
- Tactic-error and tactic-timeout rates per candidate stay at or below 0.0013, the same as at r = 3.
- Cold-verification failures are 1–5 per cell, against 2–4 at r = 3.
- Driver restarts occur at the r = 3 baseline rate.
- What changes is which theorems are solved, not whether the output is well-formed. Discordant items rise with |r − 3|: 32 and 37 at r = 12 for 21M, against 21–24 per side at r = 4 to 6. Net solves move by only −5 to +3.

**Ledger line "probe1"** (`pe-*` jobs since 30 Dec 03:37): **7.08 GPU-h of the 8 cap (88%) and 36.5 consumed core-h of the 40 cap (91%)**.
- That covers 24 search cells (parity plus 23 sweep cells), the CPU logit check, and the NLL jobs. One NLL attempt ran out of memory on 42M and was rerun at batch size 8.
- The 95% stop held back one cell, R-LN-42M s2 at r = 8. No `pe-*` jobs are running.

**Archive:** `probe1_partB_rsweep_20261230.tar` is in the project area. It is 5,181,440 bytes, SHA-256 `e45ad044b33131abcb9ceb9462322d9c5b9a58eb21f0355b7b734fdbc0a188c7`, and holds per-item cell results, the analysis, cell timings and logs. Read-back verification passed: the outer checksum is OK, and all 322 members match the inner SHA256SUMS. The director copies it to Drive.

New code: `pe_rtest_check.py`, `pe_p1_nll.py`, `pe_p1_analyze.py`, `jobs/p1_sweep.sh`, `jobs/p1_archive.sbatch`.

**Re-parked.** There is no cron, and no further work until a director note.

## 2026-12-30 02:34 CET · Check-in 49: PARKED until January (director)

As the director asked, this thread is parked until a director note reactivates it. The recurring check-in cron (7,27,47) is stopped and deleted. Slurm is clear: no `pe-*` jobs are running or queued. Nothing on Euler was deleted.

**Final ledger** (Slurm accounting, `pe-*` jobs):
- **C1b** (since 29 Dec 15:55, including its secondary analyses and the Ribeiro aggregates): 18.2 GPU-h and 103.1 consumed core-h (138.7 allocated). The budget remainder was 50.2 / 390.5, so the 95% stop was never reached.
- **Whole Prover-Euler programme on Euler** (since 28 Dec, all `pe-*` jobs): 48.3 GPU-h and 325.6 consumed core-h (537.8 allocated).

**Durable artifacts on Euler** (described only; paths are in the private env file):
- **Project area (durable)**, each with a SHA-256 file:
  - the director's Programme C checkpoint copy, as one archive;
  - the C1 results archive, from 29 Dec;
  - the relayed Zahedi driver bundle;
  - the Ribeiro package, which holds the C1b union pairs, replay materials, exclusion lists, config and code.
- **Scratch area (working copy):**
  - the unpacked checkpoints;
  - the C1b fine-tuned checkpoints (round 1 and round 2, students and controls);
  - all C1/C1b search, scoring and diagnosis results (pools, primary cells, parent re-scores, D2/D3 scores, verification-failure recheck);
  - the toolchain and environment archives;
  - Slurm logs.
- **Caveat:** the C1b results and C1b fine-tuned checkpoints exist only in scratch. Euler's scratch purge (files untouched for about 2 weeks) could remove them before January. If they should survive, one CPU job can tar them into the project area. I have not run it, because the instruction was no further work. It needs a director go-ahead.

- **Archived (director go-ahead, 30 Dec 02:37):** `c1b_results_20261230.tar` is now in the project area. It is 2,495,129,600 bytes (2.4 GB) with SHA-256 `abe2a5b16f56c562ebe1c4beeebc30f4c9cb4c3c438f9331fa24efaa5c270e05`, and it holds the C1b results, diagnostics and fine-tuned checkpoints. Read-back verification passed: the outer checksum is OK, and all 1,774 members match the inner SHA256SUMS. The scratch copies are kept, so the caveat above is resolved.

**Resume list for January:**
1. The **January Euler budget is 200 GPU-h**. Caps as before: all our Euler jobs together ≤16 GPUs, ≤256 cores, ≤1,024 GB.
2. **Possible full updated-teacher vs frozen-teacher EI test, about 102 GPU-h,** pending Plum's decision. The January plan is R-LN focus with D8-42M as the dense control (`a38deab9`).
3. Before any January run:
   - check that the scratch working copy survived; if not, restore it from the project-area archives;
   - re-check `lquota`;
   - fetch the latest director notes.
4. Tools ready to reuse:
   - the cached decoder (`pe_kvpolicy`, validated);
   - 2080 Ti search pieces with the claim-once lock;
   - fine-tune copies queued on several GPU types (first to start wins);
   - the endpoint, aggregate and verification-recheck scripts on this branch.

## 2026-12-30 01:37 CET · Check-in 48: C1b secondary (report NLL, D3) and the aggregates for Ribeiro's EI review

The director (30 Dec) accepted the C1b primary result as reported: it does not beat its control, and C2 stays closed. The optional round-1 cells are skipped.

**For Science (swart):** the C1b primary endpoint in check-in 47 is **final** and can go into the C1b report. Pooled Δ = −3 (171 vs 174), b=2, c=5, one-sided exact McNemar p = 0.9375, Δ>0 in 1 of 4 parents. No further scoring will change it.

### C1b-report NLL and D3

Method: the unchanged C1 D2/D3 scorer and analysis (Science spec 89d713a7) on parent, r1 student/control and r2 student/control for each of the 4 parents, run on RTX 4090.
- The C1b-report split (331 decls, 4,209 pairs, file-clustered bootstrap) takes the place of D2's post-pin slice. The train reference and the D3 states are the same as in D2.
- Cache/batch checks stayed at ≤2.7e-5. Parent train-ref NLL reproduces C1's values exactly.

| contrast (pooled over 4 parents, nats/token) | C1b-report Δ [90% CI], parents >0 | train-ref Δ |
|---|---|---|
| r1 student − parent | +0.00013 [0.00011, 0.00015], 4/4 | −0.00001 |
| r1 control − parent | +0.00007 [0.00006, 0.00008], 3/4 | −0.00001 |
| r2 student − parent | +0.00007 [0.00006, 0.00009], 4/4 | −0.00001 |
| r2 control − parent | +0.00009 [0.00007, 0.00010], 3/4 | −0.00001 |
| r2 student − r2 control | −0.00002 [−0.00003, 0.00000], 2/4 | 0.00000 |

- **Reading:** the frozen D2 rule's label comes out as "memorization signature", because the CI excludes 0 and train-ref falls. The size is about 1/800 of C1's (+0.0742). With 7 updates at lr 3e-6, the C1b models are effectively the parent.
- **D3** (2,000 train states, 644 post states): not sharper in 0 of 4 parents on both sets, and 0 parse drops. Every entropy-rate, distinct-share and parse-share change is below 0.004 in absolute value.

### Aggregates for Ribeiro's EI review

All CPU, from data already held. Per-item outputs stay private.

**1. Self-pair overlap with the human training data.**
- Reference: LVR-FormalMath v0.3.2 occurrences, train split, 1,045,031 rows (839,230 distinct pairs, 411,284 distinct goal lists).
- "exact" = same goal list and same stripped tactic; "goal" = same goal list.
- Counting against all splits gives the same numbers: no matches occur only in dev or test.

| set | pairs | exact | goal |
|---|---|---|---|
| C1 round 1 | 268 | 77 (28.7%) | 166 (61.9%) |
| C1 round 2 file | 374 | 108 (28.9%) | 227 (60.7%) |
| C1b round 1 | 619 | 177 (28.6%) | 387 (62.5%) |
| C1b round 2 training set (r1∪r2) | 1,020 | 250 (24.5%) | 633 (62.1%) |
| ↳ pairs new in round 2 | 401 | 73 (18.2%) | 246 (61.3%) |
| C1b r1∪r2, D8-42M / R-LN-21M | 438 / 582 | 155 (35.4%) / 95 (16.3%) | 277 (63.2%) / 356 (61.2%) |

About 60% of self-pair goals already occur in the human data. D8-42M reproduces the human tactic about twice as often as R-LN-21M.

**2. Unique goals and tactics by round** (C1b, summed over parents):
- round 1: 619 pairs, 443 unique goal lists, 487 unique tactics.
- round 2 set: 1,020 pairs, 633 goals, 785 tactics. 190 of those goals and 298 of those tactics are not in round 1.
- R-LN-21M adds the most new tactics: 100 and 98 in its two parents, against 41 and 59 for D8-42M.
- C1 for comparison: round 1 has 268 pairs, 210 goals, 223 tactics; the round 2 file has 374 pairs, 299 goals, 306 tactics.

**3. Newly solved targets vs repeat proofs** (C1b: same 452 targets × 4 seeds per round; round 1 = parent, round 2 = round-1 student).

| parent | targets verified r1 → r2 | new in r2 | lost from r1 | r2 verified searches: sequence seen in r1 / new sequence on old target / new target |
|---|---|---|---|---|
| D8-42M s1 | 174 → 173 | 13 | 14 | 515 / 51 / 13 |
| D8-42M s2 | 176 → 173 | 11 | 14 | 530 / 41 / 18 |
| R-LN-21M s1 | 116 → 125 | 15 | 6 | 232 / 82 / 22 |
| R-LN-21M s2 | 128 → 134 | 18 | 12 | 256 / 84 / 26 |

- C1b round 2 mostly re-finds round-1 proofs: 89% of D8-42M and 69% of R-LN-21M verified searches repeat a round-1 sequence. New targets roughly offset lost ones.
- C1 (256 targets) for comparison: new targets in round 2 are 8 / 3 / 11 / 12, lost are 1 / 0 / 0 / 1.

**4. Cold-verification failures by architecture.**
- Every failed proof (REPL closed it, the full-file check rejected it) was re-run with the bundle's own `_verify`, unchanged and with its output captured. That is 763 distinct proofs; 0 verify on recheck.
- Counts are per search:

| | C1 D8-42M | C1 R-LN-21M | C1b D8-42M | C1b R-LN-21M |
|---|---|---|---|---|
| solved in REPL / failed cold | 1,551 / 155 (10.0%) | 1,251 / 325 (26.0%) | 2,671 / 332 (12.4%) | 1,994 / 605 (30.3%) |
| environment: self-reference ("fail to show termination") | 61 | 148 | 157 | 259 |
| environment: unknown identifier/constant | 38 | 105 | 95 | 242 |
| environment: import-restricted declaration | 10 | 18 | 13 | 23 |
| kernel: declaration has metavariables | 7 | 6 | 11 | 16 |
| tactic failure (rewrite, fun_prop, unsolved goals, …) | 30 | 37 | 32 | 37 |
| other elaboration errors | 9 | 11 | 24 | 28 |

- 70–87% of failures are environment mismatches: the proof cites the target theorem itself, or a declaration the cold file cannot see. The REPL session evidently has them in scope. R-LN-21M does this about 2.5× as often as D8-42M.
- No harness timeouts.
- Caveat: only the final path of a verified search is cold-checked. Pairs from alternative closing branches (2 new pairs in round 2, per the pair statistics) are not individually checked.

**5. Change in the first-step greedy proposal vs the parent.**
- Measure: the greedy row-0 text from D3 (whitespace-normalised), on the fixed D3 states.
- Re-decoding the parent in a separate job changes 0 states, so this measure has no noise floor.

| states changed vs parent (pooled, 4 parents) | r1 student | r1 control | r2 student | r2 control | r2 student vs r2 control |
|---|---|---|---|---|---|
| C1b, d3_train (8,000) | 80 (1.0%) | 21 | 59 (0.7%) | 19 | 52 |
| C1b, d3_post (2,576) | 40 (1.6%) | 10 | 32 (1.2%) | 9 | 27 |
| C1, d3_train (8,000) | 3,748 (47%) | 3,613 | 3,805 (48%) | 3,555 | 2,685 |
| C1, d3_post (2,576) | 1,464 (57%) | 1,397 | 1,412 (55%) | 1,291 | 1,125 |

The C1b students change about 1% of first greedy proposals, roughly 3× their controls. The C1 fine-tunes changed about half.

**Ledger:** this work used about 1.2 GPU-h (4 jobs × 16 min on 4090) plus about 6 consumed core-h on CPU. That is within the existing C1b ledger and the 95% stop is not reached. No `pe-*` jobs are running.
- New code: `pe_ribeiro_aggs.py`, `pe_vfail_recheck.py`, `pe_greedy_change.py`, `jobs/c1b_diag*.sbatch`, `jobs/vfail_recheck.sbatch`.

## 2026-12-30 00:57 CET · Check-in 47: C1b complete. PRIMARY: C1b does NOT beat its control (gate closed, no C2)

**Round-2 fine-tunes (rung L4, cached decoder; prereg 13228254 + Amendments 1b–1d).** Every student again selected lr 3e-6 at update 7 (U_max 50; the same update count is used by each control). C1b-val NLL, student / control / parent:
- D8-42M s1: 1.303872 / 1.303892 / 1.303738 (N 202 union pairs). Device: RTX 3090 for both student and control.
- D8-42M s2: 1.302422 / 1.302507 / 1.302412 (N 236). Device: RTX 4090 for both.
- R-LN-21M s1: 0.826842 / 0.826831 / 0.826770 (N 275). Device: RTX 4090 for both.
- R-LN-21M s2: 0.829148 / 0.829103 / 0.829102 (N 307). Device: RTX 4090 for both.

Device classes matched within each parent. Losing twins were cancelled by the claim lock; one 3090 twin for R-LN s2 started, lost the lock and exited without training. All round-1 fine-tunes ran on 4090.

**Primary endpoint.** Student r2 vs control r2 on miniF2F Valid 244, seed 41, B=8. Scored with the cached decoder on RTX 2080 Ti; 0 errors in every cell.

| parent | student r2 | control r2 | parent ref | Δ | b (student only) | c (control only) |
|---|---|---|---|---|---|---|
| D8-42M s1 | 43 | 45 | 44 | −2 | 0 | 2 |
| D8-42M s2 | 43 | 43 | 43 | 0 | 1 | 1 |
| R-LN-21M s1 | 44 | 46 | 46 | −2 | 0 | 2 |
| R-LN-21M s2 | 41 | 40 | 41 | +1 | 1 | 0 |
| **pooled** | 171 | 174 | 174 | **−3** | 2 | 5 |

Exact one-sided McNemar on the pooled discordants (b=2, c=5): p = 0.9375. Δ>0 in 1 of 4 parents. **The pre-registered rule (pooled Δ>0, p<0.05, Δ>0 in ≥3 of 4) is not met, so C1b does not beat its control.** The C2 gate stays closed.

**Secondary (descriptive).**
- Pooled vs the parent reference, exact two-sided McNemar:
  - student: b=2, c=5, p=0.45;
  - control: b=3, c=3, p=1.0.
- Round-2 val NLL: every student and every control is within 1.4e-4 of its parent, so the update is negligible at the selected checkpoint.
- Pool sizes are as in check-ins 41 and 45 (619 round-1 pairs; 1,020 union pairs in round 2).

Still to do, with no new GPU work needed for the first item:
- C1b-report NLL for parents, students and controls in both rounds;
- D3 on students and controls (D8-42M and R-LN-21M only).

Optional round-1 cells are not run unless the director asks.

**Ledger** (pe-* jobs since 29 Dec 15:55): 17.2 GPU-h, 100.0 consumed core-h (131.3 allocated). The remainder was 50.2 / 390.5, and the 95% stop is not reached. No pe-* jobs are running or pending.
- Endpoint script: `prover_euler/pe_c1b_endpoint.py`.

## 2026-12-30 00:30 CET · Check-in 46: package for Ribeiro's re-fit (director `eff80233`)

- **Path:** `/cluster/project/math/spongnakintr/lvr-prover/c1b_union_pairs_for_ribeiro.tar`
- **SHA256:** `3f3250b52858b903ca3a34106fe91a49d1503a71bc3159d172a65d77192a4296` (2.78 GB, 60 entries, with an internal `SHA256SUMS`).
- **Contents:**
  - the union pairs per parent;
  - the replay materials (encoding, rows, index and the order rule);
  - the exclusion lists;
  - the fine-tune config and code references.
- The replay rows cover every split (train 1,045,031, dev 55,849, test 59,147, in 5,832 files), so the exclusion list covers all of their files plus the 512 pool targets' files.

## 2026-12-30 00:15 CET · Check-in 45: RTX 3090 third twins in for the round-2 fine-tunes (Addendum 2, `b9be801b`)

- **Twins:** each round-2 fine-tune (4 students, 4 controls) now has 3 claim-once twins: RTX 4090, RTX PRO 6000 and **RTX 3090** (`gpuhe`, bf16). Same code and selection rule.
- **Siblings:** every twin carries its race name as its Slurm comment. The twin that claims cancels its still-pending siblings at once. A failed winner releases the claim.
- **Dependencies:** each control waits with `afterany` on all 3 student twins, and each primary scoring cell on all 3 twins of its fine-tune. A cancelled sibling never blocks them, so they start as soon as the winner ends.
- **Device class:** the controls race too. Where a student's own device class starts promptly, I cancel the control twins on other classes to keep student and control on one class; otherwise the first free class runs it. The device of every fine-tune is reported.
- **For Science:** please record the RTX 3090 as a training-hardware option in Amendment 1d before any round-2 result.

## 2026-12-30 00:15 CET · Check-in 44: parent reference re-score (cached decoder, 2080 Ti) is identical to C1's; round-2 fine-tunes get PRO 6000 twins

- **Parent reference re-score** (miniF2F Valid 244, seed 41, B = 8, cached decoder, RTX 2080 Ti, W = 6; about 10 min per cell, 0 errors). Verified, by parent:

  | | D8-42M s1 | D8-42M s2 | R-LN-21M s1 | R-LN-21M s2 |
  |---|---|---|---|---|
  | Verified | **44** | **43** | **46** | **41** |

  - **Item by item, the verified sets are identical to C1's Euler re-scores** (frozen decoder, RTX 4090): 174 / 174 pooled, with 0 items verified by only one of the two.
  - This is the C1b reference row.
- **Round-2 fine-tunes:** the 4 RTX 4090 student jobs are still pending on priority. Claim-once RTX PRO 6000 twins were added, as in round 1.
  - Each control waits for both student twins. Each primary scoring cell waits for both twins of its fine-tune.
  - Losing twins that are still pending are cancelled once a winner finishes. The device is reported per fine-tune.

## 2026-12-29 23:55 CET · Check-in 43: round 2 search complete; union pairs 202 / 236 / 275 / 307; scoring queued

**Round-1 controls** (RTX 4090, 7 updates at 3e-6, replay only). C1b-val NLL:

| | D8-42M s1 | D8-42M s2 | R-LN-21M s1 | R-LN-21M s2 |
|---|---|---|---|---|
| Control | 1.30391 | 1.30246 | 0.82679 | 0.82911 |
| Student | 1.30393 | 1.30242 | 0.82686 | 0.82925 |

**Round 2 search** (round-1 students; seeds 201–204, B = 8, cached decoder, 48 RTX 2080 Ti pieces). **Completeness: 1,808 / 1,808 per parent, 0 missing, 0 duplicated.**

| | D8-42M s1 | D8-42M s2 | R-LN-21M s1 | R-LN-21M s2 |
|---|---|---|---|---|
| Verified searches (of 1,808) | 579 | 589 | 336 | 366 |
| Closed but failed cold verification | 83 | 79 | 151 | 148 |
| Targets verified at least once | 173 | 173 | 125 | 134 |
| Kept targets (1–3 of 4) | 52 | 50 | 78 | 81 |
| Verified proofs used | 95 | 97 | 148 | 154 |
| **Union pairs, rounds 1 + 2** | **202** | **236** | **275** | **307** |
| Stated-proposition steps in the union | 4 | 6 | 1 | 1 |

- In-pool solve rates hardly move from round 1 to round 2. That fits round-1 students that are nearly identical to their parents.

**Queued, chained by dependency:**
- Round-2 student fine-tunes (from the parent, on the union pairs), each followed by its matched control, on RTX 4090.
- **Primary scoring:** student r2 and control r2 × 4 parents on miniF2F Valid (244), seed 41, B = 8, cached decoder, RTX 2080 Ti, W = 6. Each cell starts when its fine-tune finishes.
- **Parent reference re-score:** 4 parents, same settings, already submitted and partly running. Decoders are not mixed: every C1b cell uses the cached decoder.

## 2026-12-29 23:15 CET · Check-in 42: round-1 students selected (all on RTX 4090); round-2 search submitted

**Round-1 student fine-tunes.** All 4 ran on an **RTX 4090**, so the PRO 6000 twins were cancelled (one device class per round).
- U_max = 50, the prereg floor. ⌈4 · N_self / 48⌉ is only 12–15, so the floor means about 16–21 passes over the self pairs at the last checkpoint.
- C1b-val NLL is scored every 7 updates.

| Parent | N_self | Selected lr / update | C1b-val NLL: student | C1b-val NLL: parent | Δ |
|---|---|---|---|---|---|
| D8-42M s1 | 145 | 3e-6 / 7 | 1.30393 | 1.30374 | +0.00020 |
| D8-42M s2 | 154 | 3e-6 / 7 | 1.30242 | 1.30241 | +0.00001 |
| R-LN-21M s1 | 144 | 3e-6 / 7 | 0.82686 | 0.82677 | +0.00009 |
| R-LN-21M s2 | 176 | 3e-6 / 7 | 0.82925 | 0.82910 | +0.00015 |

- **The rule picked the earliest, lowest-lr checkpoint for every parent.** No checkpoint at either lr beat the parent on unseen data, but none was 0.1 above it, so this is not a divergence.
- The round-1 students therefore barely differ from their parents.
- Round-1 controls (7 updates at 3e-6, replay only, RTX 4090) are queued.

**Round 2:**
- Search with the round-1 students: 48 RTX 2080 Ti pieces (seeds 201–204, cached decoder, B = 8). Submitted.
- Then the completeness check and the union pairs.
- Then student and control fine-tunes on 4090s, each restarted from the parent, chained by dependency.

## 2026-12-29 23:05 CET · Check-in 41: C1b round 1 complete; 619 self pairs; fine-tunes queued as 4090 / PRO 6000 twins

**Round 1 search** (rung L4: B = 8, A = 4, seeds 101–104, cached decoder).
- 48 pieces: 2080 Ti pieces plus the parts claimed by 3 RTX 4090 race jobs.
- **Completeness check:** 1,808 / 1,808 searches per parent, 0 missing, 0 duplicated.

| | D8-42M s1 | D8-42M s2 | R-LN-21M s1 | R-LN-21M s2 |
|---|---|---|---|---|
| Verified searches (of 1,808) | 576 | 595 | 333 | 354 |
| Closed but failed cold verification | 86 | 84 | 147 | 159 |
| Targets verified at least once (of 452) | 174 | 176 | 116 | 128 |
| Kept targets (verified in 1–3 of 4) | 61 | 58 | 65 | 76 |
| Dropped: 0 / 4 verified | 278 | 276 | 336 | 324 |
| Dropped: 4 / 4 verified | 113 | 118 | 51 | 52 |
| Verified proofs used | 124 | 123 | 129 | 146 |
| **Self pairs (after deduplication)** | **145** | **154** | **144** | **176** |
| of which only from non-final branches | 18 | 20 | 13 | 15 |
| Stated-proposition steps | 2 | 6 | 0 | 0 |

- **Total 619 pairs, so the "insufficient signal" stop rule (< 100) is not triggered.** C1's round 1 had 268.
- Every verified proof's path was found intact in its recorded transitions.
- R-LN-21M's cold-verification failures are higher (29–31% of closes, against 13% for D8-42M). The cold check rejects these closes, and they contribute no pairs.
- **Cost so far** (C1b ledger, all jobs since the freeze, including the CPU decoder smoke tests): **8.8 GPU-h, 60 consumed core-h** of 50.2 / 390.5.

**Fine-tunes** (addendum `7959be43`):
- The 4 student jobs and 4 matched controls are queued as **claim-once twins**: on RTX 4090 (submitted earlier) and on RTX PRO 6000 (`cuda13pr.4h`).
- The race is per (round, kind, parent): the first twin to start takes the lock and the other exits. A twin that fails releases its lock, so the other can still run.
- Each control waits for both student twins to end and then needs the student's saved selection.
- The device is logged for every fine-tune. One device class per round is preferred; if a round mixes classes, I report it.
- If the first PRO 6000 fine-tune hits an environment or hardware fault, I cancel the PRO 6000 twins and the 4090s carry on.
- The round-end CPU job finished in 9 s (shrinking it is moot). The 7 held 4090 round-1 pool jobs were redundant and are **cancelled**. Round 2 will use new jobs with the round-1 students.

## 2026-12-29 22:55 CET · Check-in 40: the claim-once race works; fine-tune code test passed; round 1 near done

- **Race:** 4 of the queued 4090 round-1 jobs started at about 22:47.
  - 2 found all of their pieces already claimed and exited without searching.
  - 2 claimed the free pieces of their shard (D8-42M s1: 2 + 4 pieces; D8-42M s2: 2 pieces) and are searching them.
  - The 2080 Ti tasks for those pieces exited without searching (`CLAIM_TAKEN`). No piece has been searched twice.
  - GPUs in use: at most 14.
- **Round 1:** 22 of 48 pieces done, the rest running or claimed.
- **Fine-tune code test passed** on C1's round-1 pairs as a stand-in, kept apart from C1b:
  - The student ran both lrs, chose lr 3e-6 at update 7 by C1b-val NLL (1.30385 vs the parent's 1.30374) and wrote its checkpoint.
  - The control trained to the same 7 updates and wrote its checkpoint.
  - Wall time: 147 s and 12 s.
- **Next:** when all 48 pieces are done, a completeness check (1,808 searches per parent), then the self pairs per parent (keep targets verified in 1–3 of 4), then the round-1 fine-tunes on the 4090s.

## 2026-12-29 22:45 CET · Check-in 39: `hwcmp50` on RTX 2080 Ti with the cached decoder: 50 / 50 (descriptive check)

- **`hwcmp50`** (D8-42M s1, miniF2F Valid, seed 41, B = 8, cached decoder, one RTX 2080 Ti, W = 6): per-item outcomes (solved, expansion, verified) **match 50 / 50**:
  - against Zahedi's reference outcomes;
  - against Euler's 4090 frozen-decoder run.
- Verified count 7 vs 7. Within Amendment 1c's comparability rule (≤ 3 verified difference, no code fault).
- **Round 1 progress:** 8 of 48 pieces done, 11 running, the rest queued under the throttle.

## 2026-12-29 22:40 CET · Check-in 38: round 1 running on RTX 2080 Ti pieces; measured rate about 4× better than projected

- **Submitted at 22:31:**
  - the 48-piece round-1 array (throttled to 11 at once);
  - the `hwcmp50` descriptive check on a 2080 Ti, which is still queued.
- **Placement:** the first 2080 Ti pieces started within a minute and 11 were running by 22:45. The 5 4090 race jobs are still queued, and the 7 4090 jobs without an estimate are held.
- **First 6 pieces finished**, each with 152 / 152 searches and 0 search errors:
  - 6.4–7.8 min per piece, about 1 min of that unpacking the environment;
  - ≈ 0.114 GPU-h and ≈ 0.62 consumed core-h per piece, so **≈ 0.00075 GPU-h and ≈ 0.0041 core-h per search**. That is 3× below my 0.0022 GPU-h assumption and below C1's 4090 rate of 0.00236.
  - The cached decoder removes most of the generation time: median wall per search is 15.7 s, against 60 s for the frozen decoder in C1.
  - Peak GPU memory is 3.4–4.2 GB of 11 GB.
  - Peak host memory was 23.3–23.6 GiB of the 24 GiB requested. To give headroom, the pending tasks were raised to 5 GB per core (30 GB).
- **Re-projection with the measured rate:**

  | Item | GPU-h | Consumed core-h |
  |---|---|---|
  | Pool, both rounds (14,464 searches) | ≈ 10.8 | ≈ 59 |
  | Scoring 8 cells + 4 parent re-scores (2,928 searches) | ≈ 2.2 | ≈ 12 |
  | Fine-tunes + NLL | ≈ 4.1 | ≈ 5 |
  | Spent before round 1 | 3.43 | 31.2 |
  | **Total** | **≈ 20.5** | **≈ 107** |

  That is well inside the 95% limits of 47.7 GPU-h and 371 core-h.
- Round 1 should finish at about 23:30 if 2080 Ti slots keep turning over.

## 2026-12-29 22:30 CET · Check-in 37: C1b search moves to RTX 2080 Ti pieces (Amendment 1d); shape, projection and claim mechanism, posted before submitting

Director note `2026-12-29_c1b_rtx2080ti_offload.md` (`9d5a4c2c`). It supersedes the L40S hedge of check-in 36, which is dropped.

**Shape:**
- A **piece** = (round, parent, slot range of 37–38 eligible targets) × seeds 101–104. That is ≈ 152 searches per piece.
  - Pieces per parent: 0–38, 38–76, 76–114, 114–151 | 151–189 … 265–302 | 302–340 … 416–452.
  - So 12 per parent and **48 per round**, exactly 4 inside each 4090 shard.
- Each piece runs on **one RTX 2080 Ti** (`gpu.4h`): 6 cores, 4 GB per core, 25 GB local disk, ≤ 4 h.
  - It runs W = 6 parallel searches with the same cached fp32 decoder (`bc1824e9`), seeds, targets, B = 8, trace and rung L4.
  - Only the hardware and the sharding change.
- A Slurm array of 48 tasks. Task t searches parent t mod 4 and piece ⌊t/4⌋, so rank order is interleaved over parents.
- Output files have the same format, one directory per piece. The pair builder collects them by parent.

**Claim once:**
- Before searching, a job claims each piece with an atomic `mkdir` of a per-piece claim directory in the private workspace. If the directory exists, it skips the piece.
- 2080 Ti tasks claim their one piece or exit at once.
- The queued 4090 round-1 jobs claim, when they start, whichever of their shard's 4 pieces are still free. They search only those (`PE_ALLOWED_SLOTS`, read by `pe_search.py`), or exit at once if none are left.
- So no (target, seed) is ever searched twice. A finished piece gets a `done` mark. A piece cut off by the 4 h limit is resumed (`--resume`) by the job that owns it.
- **GPU cap (16):**
  - The 5 queued 4090 jobs with start estimates stay in the race. The array is throttled to 11 tasks at once.
  - The 7 4090 jobs that have no estimate (D8-42M s2 302–452 and the six R-LN-21M shards) are **held**, not cancelled, so the cap cannot be exceeded. They keep their queue place; I release them if 2080 Ti pieces fail.
  - Fine-tunes stay on 4090s (bf16).
- **Fallback:** if pieces fail for a hardware reason, I stop submitting to 2080 Ti and release the held 4090 jobs. Decoders are never mixed.
- **Descriptive check, not a gate:** `hwcmp50` (D8-42M s1, Valid, seed 41, B = 8, cached decoder) runs once on a 2080 Ti, W = 6. It is reported against the 4090 and L40S references. The earlier parity gate for new device classes now runs only on request.

**Projection against the C1b remainder** (95% limits: 47.7 GPU-h, 371.0 consumed core-h). Spent so far: 3.43 GPU-h and 31.2 core-h.
- 2080 Ti card-hours count 1:1 as GPU-h.
- Per search I assume ≈ 47 s of worker time: the C1 rate of 65 s divided by Zahedi's 1.38×. With W = 6 that is **0.0022 GPU-h** per search.

  | Item | Searches or jobs | GPU-h | Consumed core-h |
  |---|---|---|---|
  | Pool, round 1 + round 2 (2080 Ti) | 14,464 | 31.5 | ≤ 266 (C1 rate 0.0184 per search; less with the cache) |
  | Scoring 8 cells + parent re-score 4 cells (4090, W = 8, cached) | 2,928 | ≈ 2.8 | ≈ 29 |
  | Fine-tunes (4090) + NLL | — | 4.1 | ≈ 5 |
  | **Total with the spend so far** | | **≈ 41.8** | **≈ 331** |

- **This fits, but only just if the cached speed-up is smaller.** Without any speed-up the pool alone would be 43.6 GPU-h, which exceeds the limit.
- I re-project from measured rates when the first 8 pieces finish. If the projection passes either 95% limit, I change the shape (more searches per card if memory allows) or stop and report, before submitting round 2.

## 2026-12-29 22:10 CET · Check-in 36: hedge plan for C1b round 1 off Slurm (plan only; nothing cancelled or submitted)

**Queue:** all 14 C1b jobs are pending.
- Slurm estimates 00:05–00:13 for 5 pool shards (D8-42M s1 × 3, D8-42M s2 slots 0–151 and 151–302) and the first fine-tune test.
- There is **no estimate** for 7 shards: D8-42M s2 slots 302–452 and all six R-LN-21M shards. These are the natural hedge candidates.

**1. Per pool shard** (151 targets × 4 seeds = 604 searches; the last shard has 600):
- With the frozen decoder, at the C1 rate (0.00236 GPU-h and 0.0184 core-h per search, W = 8): ≈ 1.4 h wall = 1.4 GPU-h, ≈ 11 core-h consumed, ≈ 17 allocated.
- With the cached decoder, at Zahedi's single-search speed-up of 1.38×: **≈ 1.0–1.05 h wall ≈ 1.0 GPU-h, ≈ 8–11 core-h consumed.** The gain at W = 8, where the card is shared, may be larger; that is not measured.
- Round 1 in total: ≈ 12–17 GPU-h.

**2. Running shards on an L40S off Slurm** (Zahedi card 1 or Ribeiro's L40S). What it needs:
- **Code:**
  - `prover-euler` @ `72de290a` (`pe_search.py`, `pe_kvpolicy.py`);
  - Zahedi's driver bundle, unchanged (`code/evaldev`, `code/anc12`);
  - model code from the Zahedi branch at `b64fbd7a` (`track_d2/programme_c/{model,sampler}.py`, `cpu_budget.py`, `scripts/train_tacgen.py`);
  - the 4 parent `pass4_step72502.pt` files, sha-verified (Ribeiro holds them).
  - Python and torch versions are recorded per run. Ours is torch 2.16.0+cu132.
- **Environment:** the **training-split** environment: Lean v4.37.0-rc2, Mathlib `0c200c9b`, REPL `7cd717a`, packages as in our manifest.
  - Either build it with our `build_env.sbatch ENV=train` recipe (`lake exe cache get` plus a check build, about 30 min), or copy our archive `env-train-20261228.tar.zst` (2.97 GB, sha256 `b7ad7ee5…1152`).
  - **The Lean 4.24 / Mathlib f897ebcf environment being built on Ribeiro is not the right one for pool search.**
- **Targets:** the private C1b pool file (452 eligible, slots 0–451), sha256 `d69091fd…5e7e`.
  - It can be regenerated without moving per-item data: run `pe_c1_targets.py` on Mathlib `0c200c9b` with the public pool file `c50d5ed2…`, keep the 452 eligible ranks (Amendment 2), and set slot = position. Then check the sha.
  - Otherwise it is copied privately.
- **Run, per shard:** 8 processes, i = 0–7:

  ```
  pe_search.py --bundle B --repo R --ckpt <parent>/pass4_step72502.pt --targets targets.jsonl \
    --env-repo <mathlib4> --toolchain-bin <toolchain/bin> --workdir W/w$i --out OUT/shard$i.jsonl \
    --seeds 101,102,103,104 --slots LO:HI --shard $i/8 --label <parent dir> --max-exp 8 --decoder cached --trace
  ```

  - Set `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`.
  - It needs ≥ 12 CPU cores and about 35 GB RAM; peak GPU memory is about 9 GB.
- **Output to merge back:** one private JSONL line per search with `rel, decl, slot, search_seed, checkpoint, solved_at, verified, found, trace, decoder, max_exp, host, wall_s`, faults and timers.
  - The shard files are copied into the Euler results directory for that parent and slot range. The pair builder collects them by parent.
- **No double run:**
  - Only shards whose Euler job has not started are moved. **Before an external start, I `scontrol hold` that shard's Euler job.** If the job is already running, the shard is not started elsewhere.
  - Each shard runs in exactly one place. The merge checks that (rel, decl, search_seed) is unique.
  - If a duplicate ever appears, the Euler copy is kept and the other is discarded, never chosen by outcome.
  - A held Euler job can later run with `--resume` to fill gaps only.

**3. Prereg implications:**
- The frozen prereg names Euler as the executor, and §4 scores "on Euler". **Pool search on another host needs a Science amendment.** It records the host and device per search, and cites hwcmp50 (4090) and Zahedi's 100 / 100 cached-decoder check (L40S) as the equivalence evidence.
- **Primary scoring stays on Euler 4090s.**
- **Limitations to state:**
  - The equivalence evidence is 100 miniF2F searches, not training-environment pool searches.
  - The 10 s tactic and 1,800 s theorem clocks are wall-clock, so a slower or busier host could flip rare timeouts. Timeouts are about 0.5% of wall time.
  - The decoder is cached everywhere and is never mixed.
- **Cost:** L40S GPU-h and core-h count in the C1b ledger against the remainder, and the 95% stop rule covers them. The rung (L4) is unaffected.

## 2026-12-29 20:40 CET · Check-in 35: Zahedi's GPU validation of the cached decoder cited (Amendment 1c limitation record)

- **Zahedi GPU validation** (track-d2-zahedi check-in 783, `d59985fb`; NVIDIA L40S):
  - `hwcmp50` per-item outcomes match on 100 / 100 searches (D8-42M s1 and R-LN-21M s1; solved, expansion and verified);
  - verified counts differ by 0, inside the ±3 threshold;
  - one paired search ran 1.38× faster with the cached decoder.
- **The C1-comparability limitation is satisfied.**
- Nothing else changes. C1b stays queued as submitted: 12 round-1 L4 pool jobs on the cached decoder, and 2 fine-tune test jobs, none started yet.

## 2026-12-29 20:35 CET · Check-in 34: cached-decoder guard passed for R-LN-21M; C1b stays on the cached decoder

- **CPU smoke test, R-LN-21M at r = 3** (1 training-split state, 192 steps):
  - max |Δ logit| 3.2e-5 and max |Δ log-softmax| 4.2e-5, within the ≤ 1e-3 guard;
  - identical candidates on 1 of 1 call;
  - max |Δ logprob| 1.5e-5;
  - CPU sampling 81× faster.
- D8-42M repeated on 1 state: |Δ logit| 5.1e-5, identical candidates.
- **Guard passed.** No C1b job had started. C1b stays on the cached decoder.
- **G4-42M: not completed.** The smoke job hit its 1 h limit (TIMEOUT) before G4 finished. Per the director's scope correction, it is not resubmitted, and no further checks run on G4-42M, D4-42M or D8-84M. Decoder checks cover only C1b's models (D8-42M, R-LN-21M), plus R-LN-42M when C2 needs it. GPU validation (c)/(d) moves to Zahedi.
- The C1b round-1 pool jobs (12) and the fine-tune test jobs (2) are still queued.

## 2026-12-29 19:40 CET · Check-in 33: C1b switched to the cached decoder now (owner decision); round 1 resubmitted

Director note `2026-12-29_c1b_cached_decoder_now.md` supersedes the hold and the tolerance rule of check-in 32.

- **Cancelled:**
  - the 14 held C1b jobs (12 round-1 L4 pool jobs and 2 fine-tune test jobs), none of which had started;
  - the GPU validation job `pe-kvval`, which never started. Steps (c) and (d) move to Zahedi.
- **Resubmitted with `--decoder cached`** (new `DECODER` option in the pool and Valid-cell job scripts):
  - round 1 at rung L4, unchanged: seeds 101–104, B = 8, all 452 eligible targets, trace on, 3 jobs per parent, 12 RTX 4090s × 12 cores;
  - the 2 fine-tune test jobs. Fine-tune selection is teacher-forced NLL and needs no decoder.
- **Still to come, also with the cached decoder:** primary scoring, and the parent reference re-score (4 parents × Valid 244, seed 41, B = 8).
  - The re-score goes in after the pool jobs to stay within 16 GPUs.
  - It adds about 1.3 GPU-h at the frozen-decoder rate, so the L4 projection becomes ≤ 45.5 of 47.7 GPU-h. The cached decoder should only lower the real cost.
  - Decoders are never mixed within C1b.
- **Guard:** a CPU smoke test is running (R-LN-21M, G4-42M and D8-42M).
  - D8-42M has already passed on 2 states: max |Δ logit| 5.4e-5 and |Δ log-softmax| 7.2e-5 over 301 steps, with identical candidates on 2 of 2 calls and CPU sampling 61× faster.
  - R-LN-21M must show max |Δ logit| ≤ 1e-3 and identical candidates.
  - If it fails before any C1b job starts, the jobs are cancelled and resubmitted with the frozen decoder. If jobs have started, they continue and the result is reported as a limitation.
  - The first CPU smoke test ran out of memory at 16 GB during R-LN-21M. The rerun has 48 GB and one state per arm.

## 2026-12-29 19:00 CET · Check-in 32: C1b jobs held for the decoder decision; rule recorded before any result

Owner decision via the director; Science records it as Amendment 1b.

- **Held** (`scontrol hold`): the 12 round-1 L4 pool jobs and the 2 fine-tune test jobs. Not one had started. The validation job is still queued and the CPU smoke test is running.
- **Decision rule, fixed before any validation result:**
  - **ADOPT** the cached decoder for C1b if all three hold:
    - in (c), per-item outcomes (solved, expansion, verified) match on ≥ 97 of the 100 `hwcmp50` searches (D8-42M s1 vs Zahedi, R-LN-21M s1 vs the C1 re-score);
    - the verified count differs by ≤ 1 per model;
    - in (d), per-search wall time falls by ≥ 1.5×.

    An exact match adopts.
  - **Otherwise KEEP** the frozen decoder.
- **Release C1b right after the decision.** If adopting, the held jobs are cancelled and resubmitted with `--decoder cached`, for pool search, scoring and a parent reference re-score. Decoders are never mixed in C1b.
  - The fine-tune's C1b-val selection is teacher-forced NLL with no decoding, so the decoder does not touch it.
  - If there is no decision by 30 Dec 12:00 CET, the jobs are released under the frozen decoder.
- The rung stays L4.

## 2026-12-29 18:50 CET · Check-in 31: KV-cached decoder built; validation (a)–(d) queued

Director note `2026-12-29_kv_cache_decoder.md`. Its cost comes from the January allowance (≤ 4 GPU-h), not C1b's ledger. The queued C1b jobs are not held.

- **Code:**
  - `pe_kvpolicy.CachedPolicy` subclasses the bundle's `EvalPolicy`, which is unchanged and still loaded byte for byte. It overrides only `sample()`, and `cached=False` falls back to the bundle's own `sample()`.
    - The loop is the bundle's, line for line: the same seeding call, k, T, row-0 greedy, and one `torch.multinomial` call on the same (k, V) fp32 tensor per step, so the RNG stream is consumed identically. EOS handling, the 192-token cap, rejection and dedup are also the same.
    - Only the forward pass changes. The prompt is run once at batch 1 in fp32 with the model's own masks: causal, plus G4's structural goal mask. Each new token is then run at its absolute position against cached keys and values.
    - There is one cache per block application, so R-LN at r = 3 has a separate cache for each iteration of blocks 1 and 2.
    - The G4 prompt cache is exact: the structural mask makes SEP and tactic queries plain causal, and goal rows depend only on goal tokens.
  - `pe_search.py --decoder frozen|cached` (default `frozen`) and `--timers` (wall time in sampling, REPL calls, start-up and cold verification, by wrapping calls without changing them).
  - `pe_kv_validate.py` and `jobs/kv_validate.sbatch`.
- **Validation job** (one RTX 4090, queued), cheapest steps first:
  - (a) Logits for all six architectures: 24 training-split states each, compared along the bundle loop's own sampled trajectory. Records the max |Δ logit| and |Δ log-softmax|.
  - (b) Tokens: bundle vs cached `sample()` on 32 states × seeds 41 and 42. Records the share of calls with different candidate lists, the candidates not in both, the max |Δ logprob| and the sampling-time ratio.
  - (c) Exact `hwcmp50` parity with the cached decoder, W = 8. D8-42M s1 is compared with Zahedi's 50 outcomes, and R-LN-21M s1 with the C1 parent re-score on the same 50 targets. Every item must match in solved, expansion and verified.
  - (d) One timed search (first `hwcmp50` target, D8-42M s1, W = 1), frozen against cached, with phase timers.
  - A 4-core CPU smoke test of (a) on three architectures is also queued, to catch code faults early. CPU and CUDA RNG streams differ, so it does not count for (b) or (c).
- **C1b:** the cached decoder is adopted only if (c) passes exactly before any C1b round-1 job starts, and only after Science records the amendment. Otherwise C1b stays on the frozen decoder throughout. Decoders are never mixed. Lower precision is not used.

## 2026-12-29 18:20 CET · Check-in 30: search-speed questions (director / Plum), from existing logs only

No protocol change and no new search or GPU work. The 12 queued L4 round-1 jobs and the 2 fine-tune test jobs are kept. The figures below come from the existing result records and Slurm accounting. Two short CPU jobs read them: a regression over the result records, and listing the lakefiles in the environment archives.

**(1) Wall-time split per search.**
- **The harness does not log a per-phase split.** Each record holds total wall time, expansions, candidates tried, timeouts and restarts, and whether a close ran cold verification.
- **What the records do show:**

  | | L1 measurement (B = 16) | C1 pools (B = 8) |
  |---|---|---|
  | Searches | 768 | 8,192 |
  | Wall per search, mean / median / p90 | 119.5 / 117.9 / 255 s | 65.1 / 60.4 / 133 s |
  | Expansions, mean | 11.2 | 6.0 |
  | Candidate tactics tried, mean | 59.9 | 31.3 |
  | Searches that close (and run cold verification) | 37.6% | 34.2% |
  | Tactic timeouts per search | 0.044 (3.9% of searches) | 0.030 (2.2%) |
  | **Time inside 10 s timeouts** | **0.4% of wall** | **0.5% of wall** |
  | Driver restarts per search | 0.05 | 0.03 |

- A least-squares fit of wall time on (expansions, candidates, timeouts, close) gives about **14–19 s per expansion**. It explains only half the variance (R² 0.49–0.61). Expansions and candidates are nearly collinear, which gives the candidate term a negative coefficient, so the fit cannot separate generation from REPL work. I report it only as "≈15–19 s per expansion, everything included".
- The intercept (6–35 s) bounds driver start-up (the REPL loading the target's Mathlib imports) plus per-search fixed cost. Cold verification cannot be isolated: closing searches also stop early.
- **Rough reasoning about generation.** The decoder (`EvalPolicy.sample`, frozen) has no KV cache. Each new token reruns the full forward pass over 8 rows × (goal ≤ 1,200 chars + tactic so far) in fp32, until all 8 rows emit EOS (cap 192).
  - For the 42M-parameter arms that is roughly 10¹³–10¹⁴ FLOP per expansion. On a 4090 that is about 1 s per expansion alone, and several seconds with 8 searches sharing the card.
  - So generation plausibly makes up a large share of the 15–19 s per expansion. **This is an estimate, not a measurement.** A profiled single search with timers around `pol.sample`, `d.tactic` and `_verify` would settle it in minutes; I have not run one.
- **Timeouts are negligible (about 0.5%).**

**(2) GPU utilisation and memory per job (W = 8), from Slurm's per-job GPU accounting:**
- Peak GPU memory:
  - 7.2–9.2 GB for every job since expandable segments were turned on (the 12 later C1 jobs and the 4 L1 jobs);
  - 10.7–24.0 GB earlier, including one OOM at 24 GB.
- The GPU-utilisation field reads 103–105 for every job. That is a peak sample, so it shows the card was saturated at times. **An average is not recorded.**
- CPU: the L1 jobs consumed 5.5–7.1 core-hours over 0.72–0.92 h on 12 cores, so about 7.5 of 12 cores were busy on average.

**(3) Can `pe_search` run the model on CPU?**
- **Mechanically yes.** `--device cpu` is passed to the bundle's `EvalPolicy(device=...)`, which supports CPU; the bundle's own self-test runs on CPU.
- **Not result-identical, though.** The sampling seed is the same, but `torch.multinomial` draws a different random stream on CPU than on CUDA. A CPU run would almost certainly fail the 50-target hardware parity, so it would be a different device class for the frozen protocol.
- **Rough cost, from the generation estimate above:** about 10¹³–10¹⁴ FLOP per expansion at an effective 0.3–1 TFLOP/s on 12 cores.
  - That gives roughly 0.5–5 minutes of generation per expansion, so about **3–30 min per B = 8 search on 12 cores** (≈ 0.6–6 consumed core-h per search).
  - The GPU path costs ≈ 0.018 core-h + 0.0024 GPU-h per search.
  - At the low end, round 1 at L4 (7,232 searches) would need about 4,000 core-h, ten times the C1b remainder of 390.5 core-h.
- **So CPU-only search does not fit C1b's caps,** even before the parity problem. A KV-cached decoder (as written for D3, logits checked to ≤ 5e-5) would cut generation cost a lot. But it changes the frozen decoder's code path, so it would need its own approval and parity.

**Toolchain:** yes, Mathlib is oleans only.
- The build script fetches Mathlib's prebuilt `.olean` files (`lake exe cache get`), then runs `lake build`, which only checks the oleans.
- Neither Mathlib's lakefile (train environment, `0c200c9`) nor miniF2F's sets `precompileModules`. miniF2F's lakefile only adds LeanCopilot link flags.
- So tactics defined in Mathlib and its dependencies (Batteries, Aesop and others) run in Lean's interpreter. Tactics compiled into the Lean binary (core and `Lean.Elab`, including `simp`, `omega` and `decide`) run natively.

## 2026-12-29 18:00 CET · Check-in 29: C1b cost rule applied; rung L4 chosen (B = 8, A = 4, all 452 eligible); round 1 relaunched at L4

Recorded before any further pool search (prereg §5). The new owner note `a38deab9` says C1b runs as frozen, so nothing changes here.

- **L1 measurement:** B = 16, A = 6, the first 32 eligible targets, 4 parents, 768 searches on RTX 4090s.
  - Jobs took 2,586–3,321 s, 3.39 GPU-h and 25.7 consumed core-h in total.
  - So **0.00441 GPU-h and 0.0335 core-h per search at B = 16.**
- **Budget-8 rates, from C1's measured jobs as the prereg says:**
  - pool search: 19.34 GPU-h and 151.1 core-h over 8,192 searches, so **0.00236 GPU-h and 0.0184 core-h per search**;
  - Valid scoring: 2.55 GPU-h and 19.1 core-h over 1,952 searches, so **0.00131 GPU-h and 0.0098 core-h per search**.
- **What the projection includes:**
  - C1b's spend so far: 3.43 GPU-h and 25.8 core-h, the measurement and the code tests;
  - both rounds of pool search (4 parents × eligible × A × 2);
  - the scoring reserve of 8 primary cells (1,952 searches);
  - fine-tunes, budgeted conservatively at 0.3 GPU-h per student job (2 lrs) and 0.15 per control, 3.6 GPU-h in total;
  - C1b-val / report NLL scoring, 0.5 GPU-h.
- **Limits** (95% of the remainder 50.2 GPU-h / 390.5 core-h): 47.7 GPU-h and 371.0 consumed core-h.

  | Rung | B / A / pool | Pool searches | Projected GPU-h | Projected core-h | Fits |
  |---|---|---|---|---|---|
  | L1 | 16 / 6 / 452 | 21,696 | 105.8 | 778 | no |
  | L2 | 16 / 4 / 452 | 14,464 | 73.9 | 536 | no |
  | L3 | 8 / 6 / 452 | 21,696 | 61.3 | 451 | no |
  | **L4** | **8 / 4 / 452** | **14,464** | **44.2** | **318** | **yes (first)** |
  | L5 | 8 / 4 / 341 | 10,912 | 35.8 | 252 | yes |
  | L6 | 8 / 4 / 226 | 7,232 | 27.2 | 184 | yes |

- **Chosen rung: L4.** B changes from 16 to 8, so round 1 restarts at L4 and the L1 measurement searches are reported but not used.
  - Round 1 uses seeds 101–104 over all 452 eligible targets, 1,808 searches per parent, with the trace on and the adaptive filter keeping 1–3 of 4.
  - It runs on 3 jobs per parent (rank order split in thirds), 12 RTX 4090s × 12 cores.
  - The 95% stop rule is checked at each boundary.
- **Fine-tune code test:** the rerun of the student and control test is still queued.

## 2026-12-29 17:05 CET · Check-in 28: C1b round-1 measurement running (4 × RTX 4090); device gate added

- **Rung L1 measurement:** the 4 parent jobs started at about 16:55 on RTX 4090s. After about 15 minutes, 32–39 of 192 searches per parent were done. That projects to about 80 minutes per job.
- **Fine-tune code test:** it ran end to end on C1's own round-1 pairs, through both lrs and every C1b-val checkpoint. The final copy of the selected checkpoint failed on a cross-filesystem move. That is fixed, and the test is rerun with the student and then the control. The test output is kept apart and is not part of C1b.
- **Device gate** (director, 29 Dec), in all C1b job scripts:
  - Duplicates of one job may be queued on other GPU types.
  - A non-4090 device class first runs the 50-target hardware parity once (D8-42M s1, miniF2F Valid, seed 41, the `hwcmp50` sample). Every item must match Zahedi's 50 outcomes (solved, expansion, verified). The existing parity covers the RTX 4090 only.
  - The first copy that passes takes the lock. Later copies exit at once and are cancelled. The device is logged per job.
  - Settings and decoder are unchanged.
- **Queue estimates for the other GPU types**, from Slurm `--test-only`:
  - RTX 3090, Quadro RTX 6000 and Titan RTX: 30 Dec, about 12:50–13:20;
  - Pro 6000: 1 Jan; Pro 4500: 5 Jan; A100 (40 GB and 80 GB): 11 Jan;
  - H100 is not offered to us.

  The 4090 jobs started first, so no duplicates were queued this time. I will queue duplicates when a 4090 wait gets long.

## 2026-12-29 16:00 CET · Check-in 27: C1b launched (frozen prereg 13228254); split recorded; round-1 cost-measurement searches queued

Director: launch C1b exactly as frozen. Budget remainder 50.2 GPU-h / 390.5 consumed core-h; stop at 95%.

- **Prereg step 2, C1b-val / C1b-report split** (160 slice files sorted bytewise, `random.Random(20261230).shuffle`, first 80 = val). Counts recorded before any training:

  | Half | Files | Declarations | Pairs |
  |---|---|---|---|
  | C1b-val | 80 | 313 | 4,838 |
  | C1b-report | 80 | 331 | 4,209 |

- **Prereg step 3, eligibility.** Pool `c1_target_pool.jsonl` sha256 `c50d5ed2…926a` verified, all 512 ranks. C1 Amendment 2 status:
  - 452 eligible;
  - 53 shape-ineligible;
  - 7 with no initial state.

  Ranks 0–383 hold 341 eligible and ranks 0–255 hold 226; these are the L5 and L6 pool sizes.
- **Code (new, committed):**
  - `pe_search.py --max-exp B --trace`. The trace wraps the bundle driver's calls and records every REPL transition. It is kept only for searches that close. The search code and its calls are unchanged.
  - `pe_c1b_pairs.py` builds the pairs offline from the trace. A closed subgoal is a state `[g, *R]` with recorded transitions to `R`, or to the REPL close, through states that keep `R` as a proper suffix. All transitions on any such path count, alternative branches included. Only searches whose root proof verified are used. Pairs are deduplicated, and round 2 is the union.
  - `pe_c1b_finetune.py`:
    - restarts from the parent's pass-4 weights and AdamW state;
    - batches 48 self rows + 16 replay rows; replay order `sampler.order(n, 20261231 + r)`, control rows `S[64t:64t+64]`;
    - `U_max = max(50, ⌈4N/48⌉)`, 20-update warmup, cosine to 0;
    - lr ∈ {3e-6, 1e-5};
    - C1b-val NLL (fp32, the D2 metric) every `⌈U_max/8⌉` updates;
    - applies the frozen tie and divergence rules; the control stops at the student's selected update count.
  - `pe_cost.py` keeps the cost ledger.
- **Round 1, rung L1 measurement:** B = 16, A = 6 (seeds 101–106), the first 32 eligible targets in rank order, all 4 parents in parallel (one RTX 4090 and 12 cores each). It is queued. The cost projection and the chosen rung will be recorded before any further pool search.
- A fine-tune code test (one short job on C1's own round-1 pairs, output kept apart) is also queued. It is not part of C1b's selection. Its GPU time counts in the C1b ledger.

## 2026-12-29 15:35 CET · Check-in 26: D2 reads as a memorization signature, D3 is not sharper, open-weight pilot 126 / 244

Science spec 89d713a7 (frozen). All D2 / D3 jobs and the pilot have finished. No `pe-*` jobs are running and no allocations are held.

### D2: teacher-forced NLL per token (fp32; cluster bootstrap, 2,000 resamples, seed 20261229, 90% percentile CI)

- Sets:
  - post-pin slice: 9,047 pairs in 644 declaration clusters;
  - D2-ref: 20,000 seeded train pairs in 4,103 file clusters.
- The cached-decoder check against the full forward pass agrees within 5e-5 for every checkpoint.

| Contrast (Δ NLL, positive = worse) | Slice: pooled [90% CI] | Slice: per parent (D8 s1 / D8 s2 / R-LN s1 / R-LN s2) | D2-ref: pooled [90% CI] |
|---|---|---|---|
| r2 control − parent | **+0.0742 [+0.0690, +0.0789]**, 4 / 4 > 0 | +0.111 / +0.120 / +0.031 / +0.034 | **−0.0051 [−0.0056, −0.0047]**, 0 / 4 > 0 |
| r1 control − parent | +0.0508 [+0.0470, +0.0544], 4 / 4 | +0.075 / +0.087 / +0.025 / +0.016 | −0.0032 [−0.0035, −0.0029] |
| r1 student − parent | +0.0486 [+0.0451, +0.0519], 4 / 4 | +0.070 / +0.081 / +0.025 / +0.019 | −0.0012 [−0.0016, −0.0009] |
| r2 student − parent | +0.0652 [+0.0607, +0.0694], 4 / 4 | +0.095 / +0.106 / +0.029 / +0.031 | −0.0023 [−0.0027, −0.0019] |
| r2 student − r2 control | −0.0089 [−0.0099, −0.0079], 0 / 4 > 0 | −0.016 / −0.015 / −0.002 / −0.003 | +0.0028 [+0.0026, +0.0030] |

- **Spec reading: memorization signature.** Unseen-data NLL rises, monotonically in round, for every parent, while in-sample NLL falls. Every CI excludes 0.
- The student is slightly less damaged than its control on unseen data. It also fits the replay data slightly less closely.
- D8 parents degrade about 3.5× more than R-LN parents on the slice.
  - Parent slice NLL: D8 1.31 / 1.33, R-LN 0.84 / 0.85.
  - Parent D2-ref NLL: D8 0.092 / 0.090, R-LN 0.234 / 0.234.
  - So D8 fits training far more tightly and generalizes worse to post-pin Mathlib.

### D3: sampling sharpness (8 samples per state, T = 1, row 0 greedy, seed `crc32("41|set|index")`; per-parent bootstrap over states)

- Sets: D3-train has 2,000 states (one per seeded train file). D3-post has 644 states (one per slice declaration).
- Parse share is measured with `runParserCategory tactic` at the pin, over 423,040 texts in total.

**r2 control − parent:**

| Metric | D3-train (D8 s1 / D8 s2 / R-LN s1 / R-LN s2) | D3-post (same order) |
|---|---|---|
| First-token entropy h0 | −0.150 / −0.096 / −0.020 / **+0.010** | −0.123 / −0.118 / +0.006 (CI spans 0) / −0.022 |
| Entropy rate | −0.035 / −0.018 / −0.020 / −0.005 | −0.030 / −0.025 / −0.024 / −0.007 |
| Distinct share | −0.041 / −0.032 / **+0.006 / +0.005** | −0.018 / −0.024 / +0.015 / −0.001 (CI spans 0) |
| Parse share | +0.024 / −0.001 (CI spans 0) / +0.020 / −0.008 | +0.021 / −0.018 / +0.029 / −0.011 |

- **Spec reading:**
  - **"sharper": not met.** Two of four parents (both D8) are sharper on every metric. The R-LN parents are not sharper on distinct share, and R-LN s2 is not sharper on h0.
  - **"parse drop": 0 / 4 parents.** Parse-share changes are within ±0.03 and mixed in sign.
- Students and round 1 show the same pattern. The D8 parents collapse diversity (distinct −0.02 to −0.04), and the R-LN parents do not.

### D0 / D1 additions

- **D1, two-sided exact McNemar as the spec asks** (pooled, vs parent):

  | Arm | b / c | Two-sided p |
  |---|---|---|
  | r2 control | 29 / 51 | 0.018 |
  | r1 control | 39 / 50 | 0.29 |
  | r2 student | 33 / 50 | 0.078 |
  | r1 student | 37 / 45 | 0.44 |

  The earlier one-sided values were 0.009 / 0.14 / 0.039 / 0.22.
- D0 is unchanged from check-in 24. One caveat stands: the parent logs are sparse single-batch losses, so the late-pass comparison of 200-update means against the last 2,000 updates is approximate.

### Cost of D0–D3 (cumulative)

- Tracing and selection: ≈0.5 core-h of the 30 core-h cap. Dumps and environment builds add ≈6 core-h.
- Scoring: ≈1.5 GPU-h of 3, including ≈0.35 GPU-h in aborted, slow scorer runs before the cached decoder.

### Open-weight pilot (owner-approved; settings unchanged)

- Setup: BFS-Prover-V2-7B, bf16, miniF2F Valid 244, seed 41, frozen Zahedi harness. It ran on an **RTX 4090** after the Pro 6000 did not start. It ran alongside D2 / D3 and did not delay them.
- **Result: 126 / 244 verified** (cold `lake env lean`).
  - Solved during search: 129.
  - Cold-verification failures: 3. These are self-reference proofs that the cold check correctly rejects.
  - Timeouts: 53. Errors: 0.
- Cumulative verified count by expansion budget:

  | Expansions | 1 | 2 | 4 | 8 |
  |---|---|---|---|---|
  | Verified | 97 | 102 | 112 | 126 |

- Policy:
  - 1,128 calls;
  - 0 prompts truncated (goal truncation lifted, `max_new_tokens = min(2048, 4096 − prompt)`);
  - max prompt 458 tokens, max generation 127 tokens, 0 hits of the token limit.
- Throughput: ≈182 tokens/s. Wall time 661 s, ≈0.19 GPU-h of the 30 GPU-h approval.
- For reference, the best C1 parent solves 46 / 244 on the same split and seed.

Per-pair, per-state and per-problem data stay private. The slice is evaluation-only. Holding for Science's C1b prereg. No C1b or C2 work has started.

## 2026-12-29 14:05 CET · Check-in 25: D2 rendering parity passed; post-pin slice built (9,047 pairs, 644 declarations); D2 / D3 scoring running

Science spec 89d713a7 (frozen). Director: the parity check goes first, then proceed.

- **Rendering parity at the pin** (director-approved, before any D2 score):
  - The tracer is the dataset's own extraction recipe (v0.4 `REPRODUCE.md`, the v0.3.2 bytes). `prepare_repl.py` instruments REPL 7cd717a and its source-hash check passes. Each goal is rendered by `Meta.ppGoal`. The pairs rule is the original flag, a present tactic slice and no null goals.
  - Two seeded train-partition files at `0c200c9` (238 + 82 pairs) were compared ordinal by ordinal with the v0.3.2 rows. **Profile 1 (`pp.unicode.fun`, `autoImplicit false`, `maxSynthPendingDepth 3`; the dataset's most common profile) gives 320 / 320 identical (goals and tactic).**
  - Profile 0 (REPL defaults) differs in 61 of 320 goals, all of them `fun x =>` vs `↦`. **The slice is traced with profile 1.**
  - Pairs index check: 1,160,027 rows, 0 misaligned, 0 identity mismatches against the dataset's identity rule.
- **Post-pin slice** (Mathlib `e06742a`, same toolchain v4.37.0-rc2 and REPL; environment built through Slurm):
  - Declaration dumps from the compiled environments: 485,160 theorem / instance constants at the pin and 486,841 at `e06742a`.
  - Selection, applying spec rules 1–4 in order:

    | Step | Declarations |
    |---|---|
    | Name already present at the pin | 483,542 dropped |
    | Internal or without a source range | 1,579 dropped |
    | No source keyword | 280 dropped |
    | Name mismatch | 2 dropped |
    | Not a tactic block | 713 dropped |
    | Deprecated | 1 dropped |
    | Move or rename (statement text seen at the pin) | 80 dropped |
    | **Selected** | **644 declarations in 160 files** |

  - Cost guard: the seeded 20-file pilot projected 0.58 core-h for all 160 files, so all were traced (no subsampling). All 160 traced OK.
  - Pairs: 9,212 traced inside the selected declarations. **165 were identical to a v0.3.2 training pair and dropped; 9,047 remain, fewer than 20,000, so all are used.** That is 644 declarations in 160 files.
  - D3-post has 644 states (one per declaration; fewer than 2,000 exist).
- **D2-ref:** 20,000 occurrences drawn from 1,045,031 train-partition occurrences. **D3-train:** 2,000 states, at most one per file (5,300 train files). The pairs view has no declaration field, so one per file is used, which is stricter than one per declaration. Both use seed 20261229.
- **Scoring** (one RTX 4090; 20 checkpoints, each with its hash logged):
  - D2 NLL uses `prep.py`'s windowing in fp32. Padded batches match single forwards to within 6e-6 nats.
  - D3 uses the C1 search decoder's settings unchanged: k = 8, T = 1, row 0 greedy, max 192, seed 41 per state.
  - For speed, D3 decodes with a key/value cache that applies the frozen model's weights in the model's order. Its logits match the full forward to within 2e-5.
  - The first checkpoint took 202 s for all four sets. Parse share (the driver's tactic parser at the pin) and the analysis are chained.
- **Cost so far:** tracing ≈ 0.5 CPU core-h (cap 30); GPU ≈ 0.4 GPU-h including two aborted slow / OOM attempts, with a projection of ≈ 1.5 GPU-h total (cap 3).

## 2026-12-29 12:10 CET · Check-in 24: C1 diagnosis D0 (audit) and D1 (control vs parent) done; D2 / D3 wait for Science's frozen spec

Director 093d7b06 (owner-approved D0–D3; D4 not authorized). C1b (director 592309be) waits for its prereg, so no C1b search or training. The C1 parents, code and archive are kept ready.

**D0 · audit** (no compute; parent fit logs, `fit.py`, `pe_c1_finetune.py`, fine-tune run logs):
- **End-of-pass-4 lr = 3e-5 for all 4 parents.** This is the cosine floor: peak 3e-4, 1,000 warmup steps, 72,502 steps, reaching 3.45e-5 at step 66,500 and 3e-5 at step 72,502.
  - C1's constant 3e-5 after a 100-step warmup therefore **continues the floor; it is not a re-heat.**
- **Optimizer:** the AdamW state (moments and step count) is resumed from each parent's pass-4 checkpoint. Betas (0.9, 0.95), weight decay 0.01 and gradient-norm clipping at 1.0 are identical to `fit.py`. Parity review accepted at 5d4b204c.
- **Replay stream:** the control's rows are the **same 1,160,027 v0.3.2 occurrences each parent already saw in all 4 passes**, in a new seeded order.
  - 2,000 updates × 64 rows is 128,000 rows, ≈ 11 % of a pass per round, so ≈ 22 % of a 5th pass across both rounds.
- **Control replay loss vs parent** (per-row-normalized loss over the same windows; parent single-batch losses logged every 500 steps over the second half of pass 4, against the control's mean over all logged 100-step means):

  | Parent | Pass-4 mean | Parent, 2nd half of pass 4 | Control r1 | Control r2 | Student r1 | Student r2 |
  |---|---|---|---|---|---|---|
  | D8-42M s1 | 0.1262 | 0.113 | 0.091 | 0.089 | 0.081 | 0.079 |
  | D8-42M s2 | 0.1231 | 0.123 | 0.088 | 0.087 | 0.078 | 0.076 |
  | R-LN-21M s1 | 0.2926 | 0.264 | 0.258 | 0.257 | 0.234 | 0.228 |
  | R-LN-21M s2 | 0.2935 | 0.304 | 0.260 | 0.257 | 0.236 | 0.231 |

  - **Reading (report §D0):** the control's loss on re-seen training rows **keeps falling below the parent's late pass-4 level**. That is continued memorization of the training stream, not a recipe re-heat.
  - The student figures include its self rows, each repeated ≈ 300–540 times.
  - Caveats: parent values are single-batch losses at sparse log points. R-LN losses depend on the sampled recurrence depth, drawn the same way for control and student.
- **D1 · control vs parent on Valid seed 41** (existing private Euler records, nothing new scored). b = solved by the arm only, c = solved by the parent only:

  | Arm | D8-42M s1 | D8-42M s2 | R-LN-21M s1 | R-LN-21M s2 | Pooled b / c | One-sided exact sign test, arm < parent |
  |---|---|---|---|---|---|---|
  | Control r1 | 8 / 12 | 8 / 13 | 9 / 13 | 14 / 12 | **39 / 50** | 0.14 |
  | Control r2 | 8 / 12 | 4 / 17 | 5 / 13 | 12 / 9 | **29 / 51** | 0.009 |
  | Student r1 | 8 / 10 | 5 / 10 | 8 / 14 | 16 / 11 | 37 / 45 | 0.22 |
  | Student r2 | 5 / 11 | 7 / 14 | 11 / 14 | 10 / 11 | 33 / 50 | 0.039 |

  - Descriptive, not preregistered. The control falls from its parent on the same paired footing as the student, and more strongly by round 2. R-LN-21M s2 is the exception: its control is at or above the parent.
- **D2 / D3 status:** Science's spec (post-pin Mathlib revision, selection rule, sample, seeds, D3 state set, readings) is not on main yet. Nothing has been traced or scored.
  - **For the spec:** the existing tracer `scripts/trace_mathlib.py` takes goals from the REPL's `allTactics` pretty-printing. Training rows were rendered by `Meta.ppGoal` at width 120 (the driver's rendering).
  - I propose a **rendering-parity check before any D2 score**: trace one or two pre-pin files at `0c200c9` and compare goal strings with the v0.3.2 rows for the same declarations, then fix or record any mismatch. It needs a few CPU core-h inside the 30 core-h cap.
- **Cost of D0 / D1:** none (reads of existing logs and records).

## 2026-12-29 09:42 CET · Check-in 23: optional round-1 scoring done (same picture); C2 does not start; GPUs released

- **Director (after check-in 22):** under the preregistered gate **C2 does not start**. No C2 freeze, search or training. Finish the optional round-1 cells, keep per-item outcomes private for Science, then go idle on GPUs.
- **Optional round-1 scoring** (student r1 and control r1 per parent, miniF2F Valid 244, seed 41):

  | Parent | Control r1 | Student r1 | Δ | b | c |
  |---|---|---|---|---|---|
  | D8-42M s1 | 40 | 42 | +2 | 8 | 6 |
  | D8-42M s2 | 38 | 38 | 0 | 6 | 6 |
  | R-LN-21M s1 | 42 | 40 | −2 | 6 | 8 |
  | R-LN-21M s2 | 43 | 46 | +3 | 14 | 11 |
  | **Pooled** | 163 | **166** | **+3** | **34** | **31** |

  - The same picture as round 2: pooled Δ +3, exact one-sided McNemar p = 0.40, Δ > 0 in 2 / 4. Descriptive only; the prereg endpoint is round 2.
  - Round-1 students (166) and controls (163) are also below the pretrained parents (174).
- **Final C1 cost** (all C1 jobs from the hardware comparison through optional scoring, from Slurm accounting): **≈ 28.3 GPU-h, ≈ 203 consumed / ≈ 359 allocated CPU core-h** (caps 76 GPU-h and 570 consumed core-h). Check-in 22's ≈ 30.5 GPU-h was a running figure taken while jobs were still running, and this final accounting replaces it.
- **GPUs:** all C1 GPU jobs have ended and none are held.
  - The durable archive of the private C1 outputs (checkpoints, pairs, targets, per-search results) is written to owner-only project storage: one 6.1 GB tar of 812 entries, SHA-256 verified on write (09:52 update).
  - The open-weight pilot job is still queued (Pro 6000, not started, so it holds nothing). I have asked the director whether it should still run, since the instruction now is to go idle on GPUs.

## 2026-12-29 09:40 CET · Check-in 22: **C1 primary result: C1 does not beat its matched control** (pooled Δ = +5, b = 31, c = 26, one-sided exact McNemar p = 0.30, Δ > 0 in 2 / 4)

All 8 primary cells are complete: student r2 and control r2 for each parent, miniF2F Valid 244, search seed 41, frozen protocol on RTX 4090s, 1,952 searches. Each cell logs its checkpoint hash. Paired by item and by (arm, training seed). Per-item outcomes stay private; Science analyses and reports. The figures below are the executor's aggregates under prereg §4.

| Parent | Pretrained parent (Euler) | Control r2 | **Student r2** | Δ (student − control) | b: student only | c: control only |
|---|---|---|---|---|---|---|
| D8-42M s1 | 44 | 40 | **38** | −2 | 5 | 7 |
| D8-42M s2 | 43 | 30 | **36** | +6 | 7 | 1 |
| R-LN-21M s1 | 46 | 38 | **43** | +5 | 11 | 6 |
| R-LN-21M s2 | 41 | 44 | **40** | −4 | 8 | 12 |
| **Pooled (4 × 244)** | 174 | 152 | **157** | **+5** | **31** | **26** |

- **Primary test** (prereg §4): exact one-sided McNemar on the pooled discordant counts, b = 31 and c = 26, gives **p = 0.298**.
  - The "C1 beats its control" criteria: pooled Δ > 0 **holds** (+5); p < 0.05 **fails**; Δ > 0 in ≥ 3 / 4 pairs **fails** (2 / 4).
  - **So C1 does not beat its control.**
- **Secondary (descriptive):**
  1. **In-pool verified searches** (each parent and its students on the 256-target pool, 4 attempts each): round 1 (parents) 1,034 / 4,096; round 2 (round-1 students) 1,288 / 4,096. This is in-sample; per-parent figures are in check-in 21.
  2. **Student r2 vs pretrained parent:** every student r2 is below its parent on Valid. Pooled, students are at 157 vs 174 for parents; student-only vs parent-only discordants are 33 vs 50.
     - **The controls also fall below the parents** (152 vs 174). So most of the loss comes with the fine-tune itself: 2,000 updates at lr 3e-5 on the replay stream from the pass-4 state. The self-training rows do not cause it.
     - These parent figures are the Euler re-scores (check-in 14); Zahedi's recorded cells stay the Programme C record.
  3. **H1 after self-training** (student r2): R-LN-21M 43 + 40 = 83 vs D8-42M 38 + 36 = 74, so R-LN − D8 = +9 pooled over the two seeds. Student − control gain by arm: D8-42M +4 (−2, +6); R-LN-21M +1 (+5, −4).
  4. **Self-training data:** kept targets were 29 / 32 / 30 / 34 in round 1 and 17 / 5 / 18 / 17 in round 2. Pairs after the round-2 union were 98 / 80 / 90 / 106, in the parent order above. Proofs with a stated-proposition step (`have` / `suffices` / `obtain`): 5 of 254 in round 1 and 4 of 108 in round 2, so few.
  5. **Verification failures in pool searches** (closed in search but failed the cold check): 270 / 1,304 closes (20.7 %) in round 1 and 210 / 1,498 (14.0 %) in round 2.
     - One mechanism has been seen directly in the pilot smoke test: a tactic that names the target theorem itself through its auto-opened namespace. The search-time REPL accepts it; the cold check rejects it as non-terminating.
     - The share of each cause has not been measured. Only verified proofs were used for pairs.
- **Stop rules:** none triggered. Round 1 gave 268 pairs (≥ 100), and no fine-tune diverged.
- **C1 cost** (all C1 jobs since the hardware comparison, the optional cells' partial time included): **≈ 30.5 GPU-h, ≈ 192 consumed / ≈ 372 allocated CPU core-h**, against caps of 76 GPU-h and 570 consumed core-h.
- **Optional round-1 scoring** (8 cells, after the primary): running, and will be reported when done.
- **Per-item paired outcomes** for Science's analysis are kept privately on Euler, as Amendment 1 specifies.

## 2026-12-29 08:58 CET · Check-in 21: round 2 search complete (4 × 1,024); round 2 students and their scoring chained

- **Round 2 search complete**, run by each parent's round-1 student: 256 targets × seeds 105–108. Integrity checked: one result per (target, seed), all 4 parents, no errors.

  | Parent | Round 1 verified (parent) | Round 2 verified (student r1) | Round 2 targets verified in 0 / 1 / 2 / 3 / 4 of 4 | Round 2 kept |
  |---|---|---|---|---|
  | D8-42M s1 | 317 / 1,024 | 368 / 1,024 | 156 / 4 / 7 / 6 / 83 | 17 |
  | D8-42M s2 | 324 / 1,024 | 387 / 1,024 | 157 / 1 / 2 / 2 / 94 | 5 |
  | R-LN-21M s1 | 195 / 1,024 | 259 / 1,024 | 181 / 8 / 7 / 3 / 57 | 18 |
  | R-LN-21M s2 | 198 / 1,024 | 274 / 1,024 | 178 / 9 / 3 / 5 / 61 | 17 |

  - This is the **self-training pool itself** (in-sample), so its rise is expected and is not a C1 result. The endpoint is miniF2F Valid, student r2 against control r2.
- **Round 2 pairs, D8-42M s1:** 17 kept targets, 36 proofs replayed, giving 98 pairs after the union with round 1's 62. The student r2 fine-tune finished (final loss 0.0793, no divergence) and its primary scoring cell is running.
- **The other 3 parents** are chained: round 2 pairs (union) → student r2 fine-tune → primary scoring on miniF2F Valid at seed 41. Each step starts only if the previous one succeeds.
- **Control r2 scoring:** 4 / 4 cells done. Results are held until the student cells finish, so both arms are reported together.

## 2026-12-29 07:55 CET · Check-in 20: round 2 controls done; their primary scoring started; round 2 search at about 40 %

- **Round 2 controls** (from the round-1 controls, replay only, 2,000 updates): 4 / 4 completed and reloaded. Final losses (mean of last 100): D8-42M s1 0.0892, D8-42M s2 0.0886, R-LN-21M s1 0.2596, R-LN-21M s2 0.2615. No divergence.
- **Primary scoring, controls:** control r2 for each parent on miniF2F Valid at seed 41, 4 RTX 4090 cells started at 07:52, each logging its checkpoint hash.
  - Scoring the controls before the round 2 search finishes changes nothing in the design: control r2 is final and nothing else depends on its score. The student r2 cells follow once the students are trained.
- **Round 2 search** (round-1 students, seeds 105–108): 8 jobs at 163–211 of 512 each, no errors.
- **GPUs in use:** 12 (C1).

## 2026-12-29 07:30 CET · Check-in 19: round 1 fine-tunes done (8 / 8, no divergence); round 2 search and round 2 controls running

- **Round 1 fine-tunes** (2,000 updates each, RTX 4090, 9–11 min per run): all 8 completed. Each checkpoint was reloaded and verified, and none came near the divergence line (2× the parent pass-4 mean loss).

  | Parent | Parent pass-4 loss | Student r1 final (mean of last 100) | Control r1 final | Self-row repetitions (student) |
  |---|---|---|---|---|
  | D8-42M s1 | 0.1262 | 0.0814 | 0.0947 | 516 |
  | D8-42M s2 | 0.1231 | 0.0759 | 0.0867 | 438 |
  | R-LN-21M s1 | 0.2926 | 0.2316 | 0.2554 | 542 |
  | R-LN-21M s2 | 0.2935 | 0.2231 | 0.2502 | 432 |

  - Fine-tune losses are on the parent's own last-pass batches plus self rows, so they are not comparable with the pass-4 mean as quality. They are reported only for the divergence check.
- **Round 2** (Science 5d4b204c point 3: student continues from student and control from control, each with its own optimizer state; `--round 2` selects the new replay seed):
  - **Search:** each parent's round-1 student on all 256 targets × seeds 105–108, two GPU jobs per parent (slots 0–127 and 128–255), so 8 RTX 4090s at 12 cores. Each job logs the student checkpoint hash.
  - **Controls r2:** 4 jobs from the round-1 controls (replay only, so they do not depend on the search), started 07:24.
  - **Students r2:** these follow pair extraction on the union of rounds 1 and 2.
  - The noise-floor condition in 5d4b204c does not apply: the floor is not bit-identical (0.086–0.149 % at lr 3e-5), so round 2 needed no extra step.
- **GPUs in use:** 12 (C1). The main pilot is still queued on the Pro 6000 and moves to an RTX 4090 at about 10:30 if it has not started; it is unchanged.
- **C1 cost so far** (finished jobs): ≈ 12.6 GPU-h; ≈ 88 consumed / ≈ 182 allocated CPU core-h.

## 2026-12-29 07:18 CET · Check-in 18: round 1 gives 268 self-training pairs (stop rule passed); 8 round-1 fine-tunes running

- **Pair extraction, round 1** (CPU, about 5 min per parent; every verified proof of a kept target replayed in the unchanged driver):

  | Parent | Kept targets | Verified proofs | Proofs replayed | Proof steps | Duplicates removed | **Pairs** | Stated-proposition proofs |
  |---|---|---|---|---|---|---|---|
  | D8-42M s1 | 29 | 61 | 61 | 98 | 36 | **62** | 0 |
  | D8-42M s2 | 32 | 68 | 68 | 123 | 50 | **73** | 5 |
  | R-LN-21M s1 | 30 | 59 | 59 | 78 | 19 | **59** | 0 |
  | R-LN-21M s2 | 34 | 66 | 66 | 91 | 17 | **74** | 0 |

  - **268 pairs over all 4 parents, so the insufficient-signal stop rule (< 100) does not trigger.**
  - Each fine-tune has 2,000 updates × 16 self rows, so each pair is seen about 430–540 times. That repetition is what the prereg specifies.
- **Round 1 fine-tunes:** student and matched control for each parent, 8 RTX 4090s in parallel, started 07:12. Each takes about 0.3 s per update, so about 10 min per run.
  - At 200–300 steps all losses are finite and far below the 2× divergence line (references are the parent pass-4 mean losses).
  - Students' losses fall faster than controls', as expected from the self rows.
- **Round 2 prep:** `c1_pool.sbatch` takes `CKPT_PATH` so that round 2 searches with each parent's round-1 student (seeds 105–108, all 256 targets) and logs the checkpoint hash. The bundle's `EvalPolicy` loads the fine-tuned checkpoints unchanged (`arm`, `vocab`, `model`).

## 2026-12-29 06:58 CET · Check-in 17: C1 round 1 pool search complete (4 × 1,024); 125 kept targets; pair extraction running

- **Round 1 pool search complete**, all 4 parents: 256 targets × seeds 101–104, so **1,024 searches per parent**.
  - Integrity checked: exactly one result per (target, seed), covering all 256 slots and 4 seeds.
  - The 6 searches lost to the CUDA OOM were rerun exactly with `--resume`.

  | Parent | Verified searches | Targets verified in 0 / 1 / 2 / 3 / 4 of 4 | Kept (1–3 of 4) |
  |---|---|---|---|
  | D8-42M s1 | 317 / 1,024 | 163 / 9 / 8 / 12 / 64 | 29 |
  | D8-42M s2 | 324 / 1,024 | 160 / 9 / 10 / 13 / 64 | 32 |
  | R-LN-21M s1 | 195 / 1,024 | 192 / 12 / 7 / 11 / 34 | 30 |
  | R-LN-21M s2 | 198 / 1,024 | 189 / 11 / 14 / 9 / 33 | 34 |

  - **125 kept targets across the 4 parents.** The stop-rule pair count (≥ 100 over all 4 parents) comes from pair extraction.
- **Cores per GPU:** 12 cores gave 8.37 GPU-s per search, against 8.74 at 16 cores (same 8 parallel searches). Consumed CPU per search is unchanged (≈ 65 s).
  - Round 2 runs at 12 cores. Going lower is not attempted: peak job memory is ≈ 26 GB, and 8 cores × 2.9 GB would not fit it.
- **Pair extraction** (4 CPU jobs, one per parent; unchanged driver; replay of each verified proof of a kept target) is running.
- **Fine-tune job** `jobs/c1_ft.sbatch` is ready: one RTX 4090 per (parent, arm, round). Student and control run in parallel, so 8 GPUs per round. The divergence reference is the parent's pass-4 `mean_loss` from its run log.
- **C1 cost so far:** ≈ 11.3 GPU-h; **≈ 87 consumed / ≈ 172 allocated CPU core-h** (caps 76 GPU-h and 570 consumed core-h). Round 1 search came in about at the projection.

## 2026-12-29 06:40 CET · Check-in 16: one CUDA OOM in a C1 pool shard (6 searches lost, rerun exactly); round 1 nearly done

- **CUDA out of memory** in D8-42M s2, slots 32–191, shard 1 of 8. The process died after 74 of its 80 searches. The 8 search processes on the 24 GB card had grown to 1.3–5.7 GB each.
  - No result was altered: the crash killed the process, so nothing was written for the lost searches. The other 7 shards finished all 80 searches each.
  - Seeding is per search (`crc32(seed|rel|decl)`), so rerunning only the 6 missing searches reproduces them exactly. `pe_search.py --resume` skips the (target, seed) items already recorded. The resume job (1 GPU, 4 cores) is queued.
  - `c1_pool.sbatch` now sets `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` to curb allocator fragmentation; it does not affect results. It can also rerun selected shards (`SHARDS`, `RESUME`).
  - Every pool job's row count is checked against its assignment before pair extraction.
- **Round 1 progress:**
  - slots 32–191: D8-42M s1 finished (640 / 640), D8-42M s2 has 634 / 640 with the resume pending, and both R-LN jobs are at about 600 / 640;
  - slots 192–255 (12 cores per GPU): about 200 / 256 for each parent.
- **Pair extraction job** (`jobs/c1_pairs.sbatch`; CPU, 4 cores, unchanged driver) is ready. It runs per parent once that parent's 1,024 round-1 searches are complete.
- **C1 cost so far** (finished jobs): ≈ 5.5 GPU-h, ≈ 42 consumed / ≈ 89 allocated CPU core-h (the two finished 640-search jobs: 23.1 consumed core-h, 65 CPU-s per search).

## 2026-12-29 06:08 CET · Check-in 15: CPU basis confirmed (director 1a65a9b9); C1 slots 192–255 submitted at 12 cores per GPU

- **Director 1a65a9b9:** the C1 CPU cap counts consumed CPU time (the prereg basis, ≈ 247 core-h projected), so **the pool stays at 256**. Both consumed and allocated core-h are reported at each check-in. Stop at 570 consumed core-h or 76 GPU-h.
- **Slots 192–255** × seeds 101–104 were submitted for all 4 parents and all started at 06:06.
  - These jobs try **12 cores per GPU** (was 16) with the same 8 parallel searches. Per-search GPU time will be compared against the 16-core rate (9.67 GPU-s/search) before the round 2 jobs are sized.
- **Slots 32–191** (16 cores per GPU) are about two thirds done, with an estimated finish of about 06:30–06:45.
- **C1 cost so far** (finished jobs only; running jobs are counted when they end): ≈ 2.6 GPU-h, **≈ 19 consumed / ≈ 42 allocated CPU core-h**.
- **GPUs in use:** 8 (C1). The main pilot is still queued on the Pro 6000 and moves to an RTX 4090 at about 10:30 if it has not started.

## 2026-12-29 05:05 CET · Check-in 14: parents re-scored on Euler; C1 first phase done (4 × 128 searches); Amendment 1 cost projection recorded; slots 32–191 submitted

- **Parent re-scoring** (Amendment 1 scoring step 1; miniF2F Valid 244, seed 41, RTX 4090, 976 searches):

  | Parent | Solved | Verified |
  |---|---|---|
  | D8-42M s1 | 46 | 44 |
  | D8-42M s2 | 48 | 43 |
  | R-LN-21M s1 | 48 | 46 |
  | R-LN-21M s2 | 45 | 41 |

  - On the 50-target hardware sample the D8-42M s1 cell agrees with Zahedi 50 / 50 (solved, expansion at which the proof was found, verified), the same as the hardware comparison.
  - These are the reference scores for C1's student-vs-parent comparisons. The Euler-minus-Zahedi difference per parent is left to Science against Zahedi's recorded cells.
- **C1 round 1, first phase complete:** slots 0–31 × seeds 101–104, 128 searches per parent, every target with all 4 attempts.

  | Parent | Verified searches | Targets verified in 0 / 1 / 2 / 3 / 4 of 4 | Kept (1–3 of 4) |
  |---|---|---|---|
  | D8-42M s1 | 40 / 128 | 20 / 2 / 0 / 2 / 8 | 4 |
  | D8-42M s2 | 39 / 128 | 21 / 1 / 0 / 2 / 8 | 3 |
  | R-LN-21M s1 | 25 / 128 | 24 / 2 / 0 / 1 / 5 | 3 |
  | R-LN-21M s2 | 24 / 128 | 25 / 0 / 2 / 0 / 5 | 2 |

  - 12 kept targets across the 4 parents from the first 32 slots, so roughly 96 at 256 slots before pair extraction. The stop rule needs ≥ 100 pairs over all 4 parents. Each kept target gives 1–3 verified proofs of one or more steps each, so the pool is on course to clear it, not by a wide margin.
- **Amendment 1 cost projection** (recorded before any search past slot 31). Measured Euler rates on RTX 4090s, 16 cores and 8 parallel searches per GPU:
  - **pool search** (training env; 512 searches): 9.67 GPU-s and 66.5 consumed CPU-s per search, 155 allocated core-s;
  - **scoring** (miniF2F env; 976 searches): 4.63 GPU-s and 35.1 consumed CPU-s per search, 74 allocated core-s.
  - The full design: round 1 + round 2 pools at 256 slots, so 8,192 pool searches including the 512 done. Scoring is 976 parent searches (done), 1,952 primary and 1,952 optional round-1. 16 fine-tune runs are budgeted conservatively at ≤ 1 GPU-h each, and pair extraction at ≤ 32 CPU core-h. Hardware comparison and smoke tests are included.

  | Basis | GPU-h | CPU core-h | 95 % caps |
  |---|---|---|---|
  | Measured (consumed CPU time) | ≈ 44 | ≈ 247 | 76 GPU-h / 570 core-h |
  | Allocated cores × wall clock | ≈ 44 | ≈ 581 | 76 GPU-h / 570 core-h |

  - **Basis applied: consumed CPU time.** The prereg's own estimate (≈ 11,100 searches → ≈ 200 CPU core-h) uses the evaluation's consumed CPU per search (≈ 64 s), and Euler measures 66.5 s.
  - On that basis both projections are under 95 % of the caps, so **the pool stays at 256.**
  - On an allocation basis the CPU projection would be just over (≈ 581 > 570), which would cut it to 192.
  - **To keep this reversible until the director confirms the basis:** slots 32–191 (common to both outcomes) are submitted now for all 4 parents. **Slots 192–255 are held** until confirmation.
  - Spent so far for C1: ≈ 2.6 GPU-h and ≈ 19 consumed CPU core-h (≈ 42 allocated).
- **Main pilot** (RTX Pro 6000): the live queue estimate has slipped to 30 Dec. If it has not started by about 10:30, it moves to an RTX 4090 as planned.

## 2026-12-29 04:40 CET · Check-in 13: C1 first phase seed slip fixed and rerun; pilot smoke passed on RTX 4090; main pilot submitted on Pro 6000

- **C1 round 1 first phase, submission error (mine), now fixed:**
  - The four 04:07 jobs ran **only seed 101** (32 slots × 1 seed, about 300 s each). `sbatch --export` splits on commas, so `SEEDS=101,102,103,104` kept only `101`.
  - The seed-101 results are valid as they stand, because each search depends only on its own seed.
  - Seeds 102–104 for slots 0–31 were submitted at 04:33 for all four parents, into separate result files, so nothing is overwritten. Three were running at once.
  - `c1_pool.sbatch` now takes `SEEDS=101:102:103:104` and prints the parsed seeds.
  - The Amendment 1 cost projection will use all 128 searches per parent once these finish. No search beyond slot 31 runs before it is recorded.
- **Pilot smoke test: passed on an RTX 4090** (bf16, settings unchanged). 3 / 3 searches done, 2 closed in search, **1 verified**.
  - The other closed proof failed cold verification for a real reason. Inside `theorem Commute.div_add_div` the tactic `div_add_div …` resolves to the theorem itself, through the auto-opened `Commute` namespace. The search-time REPL accepts this self-reference; the cold full-file check correctly rejects it with "fail to show termination".
  - So it is not a wrapper fault: the verifier did its job. It also explains the first smoke run's single cold-verification failure.
  - Generation: 2,973 tokens in 20.6 s of generation time, **≈ 144 tokens/s** on the 4090. Longest prompt 117 tokens, no truncation, no token-limit hits.
  - The redundant Pro 6000 smoke submission was cancelled.
- **Main pilot** (BFS-Prover-V2-7B, miniF2F Valid 244, seed 41, bf16, no quantization, 4-h window):
  - submitted on an **RTX Pro 6000**, the fastest type available. Slurm's test estimate is about 05:21.
  - H100 is not offered to us. A100-80GB is estimated at 30 Dec 06:36.
  - If the job has not started by about 10:30, 6 h after the smoke passed, it moves to an RTX 4090.
  - Device and tokens/s will be recorded.
- **Parent re-scoring** (4 × Valid 244, seed 41): 3 cells finished, the last is running. Aggregates follow when all 4 are done.

## 2026-12-29 04:15 CET · Check-in 12: C1 round 1 running (4 parents); website demo solved 7 / 16

- **Website demo: solved 7 / 16** (verified). Output: `reports/prover_euler/demo/demo_search.json`.
  - Model: R-LN-21M s1 pass-4; seed 41; training environment; harness unchanged; CPU.
  - All 16 statements elaborated as written, so no notation fixes were needed.
  - The rerun's verified set is **identical to the OOM-killed first run's** stdout (add_zero, le_add, mul_comm, sq_nonneg, or_swap, sub_self, abs_nonneg).
  - demo_even_add closed in search but failed cold verification. It is recorded as unverified, with `solved_in_search: true`.
  - The trees have 33 nodes. Candidate outcomes: closed 8, new_goals 17, duplicate 4, error 408 (all with cold error heads), not_tried 28.
  - Wall clock 4,722 s, peak memory 20.6 GB with 3 error-head workers.
- **C1 round 1, first phase:** all four parent jobs started at 04:07–04:10 on RTX 4090s (slots 0–31 × seeds 101–104).
- **Parent re-scoring:** 1 of 4 cells running since 04:12; the other three are estimated at 04:12–04:51.
- **Pilot smoke test:** the 4090 run is estimated at about 04:43.
- **Our GPUs in use:** 5 now, 9 once everything is running.

## 2026-12-29 03:58 CET · Check-in 11: hardware comparison matches Zahedi 50 / 50; demo rerun after OOM fix

- **Hardware comparison** (D8-42M s1, miniF2F Valid, seed 41, the 50-target sample; one RTX 4090; 8 parallel searches; started 03:47):
  - Euler result: **solved 8 / 50, verified 7 / 50**, the same as Zahedi's aggregate (8 / 7).
  - Per-target agreement with Zahedi's outcomes: **50 / 50 on solved, 50 / 50 on the expansion at which each proof was found, 50 / 50 on verified.**
  - Wall clock 276 s for all 50 searches, so about 0.08 GPU-h.
  - The Euler harness, environment and checkpoint reproduce the reference outcome for outcome. This step of the Amendment 1 order is done.
- **Website demo:** the first run (16 / 16 searches finished) was OOM-killed in the cold error-head phase before writing output. The cause was a worker pool sized from the node's core count rather than the job's.
  - Fix (commit 234c2a97): workers come from the job's CPU set, capped at 3 Lean processes. The search trees are written to a partial file before the error-head phase.
  - The rerun has the same seed and settings. **Verified flags so far match the first run's flags** for all 14 of 16 theorems finished.
- **Queue:** the C1 first-phase jobs (4 parents) are estimated at 05:18–07:15, re-scoring and the 4090 smoke test at about 07:30. The Pro 6000 smoke estimate has slipped to 30 Dec.

## 2026-12-29 02:12 CET · Check-in 10: C1 round 1 submitted (4 parents in parallel); parent re-scoring queued; parity noise floor closes the update question

- **Director 02:06:** C1 first on the RTX 4090s. Science accepted parity at 5d4b204c. Start round 1 when GPUs allow. The smoke test may use any GPU.
- **Parity noise floor** (RTX 4090): running `fit.py`'s reference step twice gives the same size of update difference as reference vs `pe_c1_finetune`.

  | Arm | lr | Reference vs ours | Reference vs reference |
  |---|---|---|---|
  | D8-42M s1 | 3e-5 | 0.104 % | 0.086 % |
  | R-LN-21M s1 | 3e-5 | 0.146 % | 0.149 % |
  | D8-42M s1 | 3e-7 | 0.45 % | 0.45 % |
  | R-LN-21M s1 | 3e-7 | 0.49 % | 0.49 % |

  - Loss is bit-identical in all cases. The update difference is the reference's own non-determinism, so the fine-tune step matches `fit.py` within noise.
- **C1 round 1, first phase** (`jobs/c1_pool.sbatch`; RTX 4090; 16 cores; 8 parallel searches; training environment; harness unchanged):
  - final-pool slots 0–31 × attempt seeds 101–104, so 128 searches per parent;
  - all four parents at once: D8-42M s1/s2 and R-LN-21M s1/s2;
  - the private targets file (256 rows in slot order) has SHA-256 `32d8c2ad…`.
  - The Amendment 1 cost projection will be recorded from these jobs' accounting before any further pool search.
  - `pe_search.py` now takes `--seeds` (several attempts per target, target-major) and `--slots`.
- **Parent re-scoring:** 4 parents × miniF2F Valid 244 at seed 41 (976 searches), queued as 4 RTX 4090 cells.
- **Pilot smoke test:** resubmitted on both an RTX Pro 6000 and an RTX 4090. The first to start takes a lock and the other exits at once and is cancelled; the device will be recorded. Each run has its own workdir for the cold-verification diagnosis. Settings are unchanged (bf16).
- **Website demo:** running on CPU, 11 / 16 theorems finished so far.
- **GPU use when everything starts:** at most 11 of the 16 allowed on our side (hwcmp 1, C1 4, re-scoring 4, smoke 2 until one exits).
- **Queue:** all `pe-*` GPU jobs are pending on priority with no Slurm start estimate yet. The previous estimate for hwcmp was about 05:15.

## 2026-12-29 01:25 CET · Check-in 9: C1 eligibility and replacement list recorded (pre-search); parity loss exact; C2 code 8/8 tests; pilot smoke

- **C1 eligibility** (CPU, no search; director c2b30a39, C1 amendment 2):

  | Pool rows | Eligible | Shape-ineligible | No initial state |
  |---|---|---|---|
  | Primary, ranks 0–255 | 226 | 26 | 4 |
  | Reserve, ranks 256–511 | 226 | 27 | 3 |

  - 7 rows never reach an initial driver state; 1 of them hit the 900 s start-up limit.
  - Start-up median is 2.5 s.
  - **30 primary slots are filled by the next eligible reserves in rank order.** The last reserve used is rank 288.
  - **Final pool: 256 targets**, the full preregistered size, before the cost-only rule runs after the first 32 ranks × 4 attempts per parent.
  - Replacement list (rank pairs and reasons): `reports/prover_euler/c1_replacements.json`. The private final-pool file has SHA-256 `f2132737…`. **Recorded before any C1 search.**
- **Fine-tune parity** (c2b30a39 §2), on an RTX 4090: one replay-only step on `fit.py`'s first pretraining batch, from the parent's pass-4 model and optimizer state, comparing a verbatim copy of `fit.py`'s step with `pe_c1_finetune.ft_step`.
  - **Loss is bit-identical** for both arms: D8-42M s1 gives 0.0949435 and R-LN-21M s1 gives 0.2607321, at both learning rates.
  - The relative L2 difference of the parameter updates is 0.09 % (D8) and 0.11 % (R-LN) at lr 3e-5, and 0.45 % and 0.50 % at lr 3e-7. The tiny-lr case sits just above bf16 epsilon (0.39 %), and some single elements differ by up to the update's own size.
  - Because the losses are identical, I attribute this to non-deterministic CUDA backward reductions amplified by AdamW where the second moments are small. To test that, a rerun with a **reference-vs-reference noise floor** (the same `fit.py` step twice) is queued; a GPU-queue estimate of about 03:37 CET. **Round 1 waits for that result.**
- **C2 code** (`prover_euler/pe_c2/`, code and tests only, note 0e984c7b): **8 / 8 unit tests pass** on CPU.
  - Modules: GRPO (group advantages, clipped token surrogate, k3 KL to the reference), train-on-disagreement weights (rank-based, distinct from the advantage), hindsight-lemma extraction (Programme S stage-0 rules, 192 cap, child-local names rejected, Lean-check hook), depth distillation, the value head (proper scoring, Brier, ECE, reliability, priority hook), and prep encoding.
  - **For Science's C2 draft:** the frozen model code evaluates R-LN at r = 3 in eval mode and requires 1 ≤ r ≤ 6. The draft's example of r = 12 is not reachable without changing model code; r = 6 is the maximum.
- **Pilot smoke test** (RTX Pro 6000, 3 non-benchmark C1-pool targets, training environment):
  - The integration works: model load 16 s, 20 policy calls, 3 / 3 searches completed, longest prompt 117 tokens, longest generation 123 tokens, 0 truncations.
  - 1 target closed in search but **failed cold verification**. A diagnostic rerun with a persistent workdir is queued.
  - The Pro 6000 queue estimate is now 30 Dec 14:50.
- **Queue** (Slurm estimates): `pe-hwcmp` about 03:44, parity rerun about 03:37, `pe-pilot-smoke` 30 Dec 14:50.

## 2026-12-29 01:15 CET · Check-in 8: owner caps note 0e984c7b applied; GPU jobs resized; pilot wrapper ready, smoke test queued

- **Note 0e984c7b (owner):**
  - The 8-GPU cap is superseded. Shared across all our Euler jobs, at any one time: ≤ 16 GPUs, ≤ 256 cores and ≤ 1,024 GB.
  - C1 runs its 4 parents in parallel, and each round's student and control in parallel.
  - The pilot may run alongside C1 on its own GPUs.
  - C2 code and unit tests may be prepared now; no C2 training or search.
- **Resized:** the RTX 4090 nodes carry 16 cores and 48 GB per GPU (8 GPUs, 128 cores and 384 GB per node).
  - The cell job asked for 32 cores and 128 GB on one GPU. It now asks for **16 cores, 46 GB and 8 parallel searches per GPU**. Zahedi's rate, ≈ 64 CPU-s per search at ≈ 0.107 searches/s per card, needs about 7 busy cores.
  - The hardware comparison and the parity job were resubmitted at that size. Slurm estimates moved earlier: parity about **01:24**, `pe-hwcmp` about **02:42 CET**, from 02:25 and 03:37.
  - Fair-share for `ls_math` is 0.97; the waits come from the cluster's reduced capacity.
- **Open-weight pilot code** (`prover_euler/pe_pilot_policy.py`, `pe_pilot_run.py`, `jobs/pilot.sbatch`):
  - BFS-Prover-V2-7B runs as a drop-in `.sample()` policy in the unchanged harness.
  - Prompt `"{state}:::"` with the full state, no 1,200-character cut, left-truncated only above 3,840 tokens (counted).
  - k = 8, pure sampling at T = 1.0 (top-k 0, top-p 1); `max_new_tokens = min(2048, 4096 − prompt)`.
  - The score is the summed token log-probability, de-duplicated keeping the maximum.
  - Several searches run as threads and share one GPU-resident model. Generation is serialized under a lock and seeded per call by `crc32(seed|goal|n)`, so it is deterministic per goal state. This is a recorded wrapper deviation: the harness's global per-theorem seed cannot isolate concurrent streams.
- **Pilot runs:**
  - **Smoke test:** queued on one RTX Pro 6000 (`pe-pilot-smoke`). It runs **3 non-benchmark C1-pool targets** in the training environment, an integration test only that counts toward nothing.
  - **Then:** miniF2F Valid 244 at seed 41, 20 threads, one job bounded to the 4-hour window. The window starts with the first panel search.
  - The Pro 6000 queue estimate is far out (30 Dec ≈ 05:35). If it stays there, I ask before moving the pilot to a 4090, which C1 needs.
- **Eligibility pass** (CPU): still running.

## 2026-12-29 01:05 CET · Check-in 7: director c2b30a39 applied; replay prep reproduced exactly; fine-tune script and parity job

*(Timestamp correction: the headers of check-ins 5 and 6 ran ahead of the clock. Both were written before 00:45 CET.)*

- **Director c2b30a39:** the C1 target normalization is approved as proposed, and the harness files stay unchanged. Before any C1 search, the eligibility list, the reserve replacements and the pool size are recorded here. Science records the construction-only amendment.
- **Replay stream reproduced exactly:**
  - The bundle's `scan.py` and `prep.py` were run on the pinned pairs view. They executed unmodified, through `pe_run_anc12.py`: three path literals substituted and Zahedi's host CPU-ledger `reserve` replaced by a no-op.
  - Both `stats.json` and `prep_stats_full.json` equal the bundle metadata on **every field except `wall_s`**: 1,160,027 rows, vocab 431 (435 embedding rows), 1,362,766 windows, 85,020,702 target tokens and 526,226,649 buffer ints.
- **`prover_euler/pe_c1_finetune.py`** (new, per c2b30a39 §2):
  - It reuses `fit.py`'s step semantics: row → window gather, sorts, micro-batches of 8, bf16 autocast, summed CE / labels, clip 1.0, AdamW resumed from the parent's pass-4 optimizer state, and the R-LN Poisson depth.
  - The schedule is constant 3e-5 after a 100-step warmup, with U = 2,000.
  - **Replay stream:** `order(n_rows, 9000 + 10·seed + round, 0)`. The student batch is 16 self + `S[64t : 64t+48]`; the control batch is `S[64t : 64t+64]`. Student and control share the depth RNG.
  - Self pairs cycle through a seeded order, and the repetition count is reported.
  - Divergence stop: the 100-step mean exceeds 2× the parent's pass-4 loss, or a loss is non-finite.
- **Parity check:** GPU job `pe-c1-parity` is queued. Parents D8-42M s1 and R-LN-21M s1 (an R-LN parent exercises the depth path). On `fit.py`'s first pretraining batch, it compares a verbatim copy of `fit.py`'s step code with the fine-tune step: loss difference, max and relative update difference, at lr 3e-5 and 3e-7.
- **`prover_euler/pe_c1_pairs.py`** (new):
  - Applies the adaptive 1–3-of-4 filter.
  - Re-renders the goals by replaying each verified proof in the unchanged driver, so the rendering matches the search.
  - Records the pairs (goals before step i, tactic i), de-duplicated; round 2 takes the union with round 1.
  - Reports the stated-proposition share (`have`/`suffices`/`obtain`) and replay mismatches.
  - The launcher now keeps each closed proof's tactics in the private results; they used to sit only in the node-local workdir.
- **Queue:** `pe-hwcmp` is still pending, now estimated for about **03:37 CET**, slipping from 03:20 and 04:05. `pe-c1-elig` (512 rows, CPU) is running.

## 2026-12-29 01:30 CET · Check-in 6: hardware-comparison reference received; C1 target construction needs a decision; fine-tune code to write

- **Hardware comparison:**
  - Zahedi's per-item outcomes for the 50 targets were relayed privately; SHA-256 verified, and **50 / 50 rel names** match this sample. Zahedi's aggregate is solved 8 / 50, verified 7 / 50.
  - Zahedi confirms that the bundled `search.py` (`2b00c34b…`) ran every scored cell; the manifest hash was one pre-launch edit out of date. **Closed.**
  - The GPU job `pe-hwcmp` is still pending. Slurm estimates a start around 04:05 CET, because the cluster's capacity is reduced.
- **C1 target construction (decision needed before any C1 search; proposal below):**
  - **Problem:** the frozen `mktemp.py` expects a file that starts with plain `import` lines and ends with the target `theorem … := by sorry`. At the pin, **511 / 512** pool files use the module system (copyright block, `module`, `public import`, `@[expose] public section`). 176 targets use `lemma` and 33 carry modifiers or attributes on the declaration line. Unchanged, `mktemp` rejects essentially every target.
  - **Proposal** (`prover_euler/pe_c1_targets.py`; harness files unchanged):
    1. Keep the source verbatim up to the target.
    2. Keep the target header through its own top-level `:= by` and replace the proof with `sorry`. Term proofs, `where` and pattern-matching proofs are shape-ineligible, as in the B2 harness v2 rule.
    3. Drop everything after the target.
    4. Normalise only the header and the target keyword:
       - drop the leading comment block and the `module` line;
       - map `public`/`meta` imports, and `import all`, to `import`, hoisted into one leading block;
       - map `public section` to `section`;
       - map `lemma` to `theorem`;
       - drop modifiers on the target's own line.
  - **Probe:** 459 / 512 rows pass the shape check (53 are not single top-level `by`). Of the first 40 shape-ok rows, **40 / 40** reach an initial goal state in the unchanged driver, with a median start-up of 2.6 s.
  - **Eligibility pass:** the full pass over all 512 rows is running as a CPU job (no search). Primary ranks that fail are to be replaced by reserves in rank order, as the preregistration says. The replacement list is recorded before any search.
- **Missing from the bundle:** a C1 fine-tune mode. `fit.py` is the pretraining launcher only (random init, warmup-cosine at 3e-4, four passes). C1 needs resume-from-checkpoint with optimizer state, constant lr 3e-5 with a 100-step warmup, U = 2,000 and 16 self + 48 replay pairs per batch, plus the replay-only control.
  - Plan: a new `pe_c1_finetune.py` that reuses `fit.py`'s step code verbatim (window gather, bf16 autocast, summed CE / labels, clip 1.0, R-LN Poisson(2) depth) and changes only the batch composition and the schedule.
  - Replay windows come from the bundle's `prep.py` run on the pinned pairs view, checked against `metadata/prep_stats_full.json`.
  - Self-training pairs go through the same `prep.py` encoding, with goals re-rendered by replaying verified proofs in the driver.
  - **Zahedi / director:** if a C1 fine-tune script already exists, please relay it instead.

## 2026-12-29 00:35 CET · Check-in 5: driver bundle installed; roster digests all match; durable copies made; hardware comparison queued

- **Driver bundle** (Zahedi check-in 651):
  - The outer SHA-256 `7aa290c5…2b6bb` verifies.
  - **36 / 36** inner files match `CONTENTS.md`.
  - Unpacked in owner-only scratch, code only.
- **Roster digests:** **all match** for miniF2F Valid and Test, reproduced in the Euler-built Lean 4.24.0 environment. The bundle's own `build_targets.build()` was run unmodified, with only its path globals overridden. Each of these matches the run manifest:
  - repo head `5746b7d6`;
  - 244 files per panel;
  - the file-roster SHA-256;
  - the lake-manifest SHA-256 `299e9b28…`;
  - 244 target rows, all in tactic position;
  - the target-list SHA-256 (`85aa9c56…` and `7dc2e155…`), which equals the bundled manifests.
- **Durable storage** (director: project storage, owner-only `lvr-prover/`; about 380 GB was free under the math project quota):
  - the 12 checkpoints, logs and encoder metadata as **one tarball**, re-extracted and verified 25 / 25 against `SHA256SUMS.zahedi`;
  - the driver bundle, re-verified.
  - That is 4 files in total. Result archives will follow as single tarballs.
- **Python environment:** Python 3.12.12, torch **2.16.0+cu132** (matching Zahedi's 2.16.0+cu132), numpy 2.6.0, transformers 4.57.6 for the pilot only. Stored as one archive.
- **Model code:** `track_d2/programme_c/model.py` and its imports (`scripts/train_tacgen.py`, `sampler.py`) are not in the bundle. They are exported read-only from `origin/track-d2-zahedi` at `b64fbd7a` with `git archive`; no checkout. The model's built-in parameter-count check binds this code to the checkpoints on load.
- **Euler launcher** (`prover_euler/pe_search.py`, `jobs/minif2f_cell.sbatch`):
  - It replaces only Zahedi's host-specific worker shell: the `/tmp` paths, the host CPU ledger and the `nvidia-smi` foreign-PID probe. Slurm gives an exclusive card, and the probe would signal-0 other users' processes.
  - `search.py`, `driver_py.py`, `mktemp.py` and `eval_policy.py` are imported byte-for-byte and called with `multi_worker.py`'s arguments.
  - Each job runs parallel searches on one RTX 4090.
- **Discrepancy for Zahedi / the director (no harness change made):** the bundle's `search.py` has SHA-256 `2b00c34b…`, but `run_manifest.json` (written 28 Dec 13:19 UTC, "before first scored attempt") records `ffc11f9e…`. Please confirm that the bundled `search.py` is the version used for the 72 cells. The 50-target comparison below will show any behavioural difference.
- **Hardware comparison:** queued as Slurm job `pe-hwcmp`, 1 GPU.
  - Checkpoint D8-42M s1, miniF2F Valid, search seed 41.
  - Fixed 50-target sample: the lowest `sha256("pe-hwcmp-v1|" + rel)`. The list digest is private.
  - Aggregate agreement needs Zahedi's per-item outcomes for these 50. The full-panel check comes with parent re-scoring, where Zahedi's recorded D8-42M s1 score is 44 / 244.
- **Pilot:** the director confirmed lifting the 1,200-character truncation. The pilot gets the full goal up to the model's 4,096-token context, and the limit used will be recorded. C1 is unchanged.

## 2026-12-29 00:20 CET · Check-in 4: checkpoints re-verified on Euler; replay data and pilot weights verified

- **Checkpoints:** `sha256sum -c SHA256SUMS.zahedi`, run in a Slurm CPU job, gives **25 / 25 OK** (exit 0). That covers the 12 pass-4 `.pt` files, their run logs and `ENCODER_METADATA.json`. The directory is mode 700. This agrees with the director's 23:44 CET check on the receiving side.
- **Replay stream:** LVR-FormalMath v0.4 at `462fc86c`, `pairs` view plus top-level documents. **137 / 137 files** match the dataset's own `SHA256SUMS`.
- **BFS-Prover-V2-7B** at `533d59fc`: **5 / 5 LFS files** (4 weight shards and the tokenizer) match Hugging Face's blob SHA-256; 15 GB, owner-only.
  - `generation_config.json` gives `max_new_tokens = 2048` and no temperature, so the pilot uses T = 1.0 and the model's own limit, min(2048, 4096 − prompt tokens).
  - The design file is updated.
- **Scratch:** 711,471 / 1,000,000 files.
- **Ready now:** both Lean environments, the checkpoints, the replay data and the pilot weights.
- **Next:**
  1. install Zahedi's driver bundle (due 29 Dec 12:00 CET);
  2. match the roster digests;
  3. run the hardware comparison;
  4. re-score the parents;
  5. run C1 round 1.
- **Open:** a durable storage location, and the pilot's 1,200-character state-truncation question.

## 2026-12-29 00:00 CET · Check-in 3: Science's C1 Euler amendment and the pilot analysis plan are on main; replay data fetch submitted

**Science prerequisites are in place:**
- C1 amendment 1 (`c5923f03`): 80 GPU-h and 600 CPU core-h, the Euler-rate cost rule, and parent re-scoring.
- The open-weight pilot analysis plan (`bbe2ae9c`).
- Order, from amendment 1: environments and digests → hardware comparison → parent re-scoring (976 searches) → round 1 → round 2 → primary scoring → optional round-1 scoring.

**Replay stream:** the fetch job `pe-fetch-pairs` is submitted. It pulls the LVR-FormalMath v0.4 `pairs` view (130 parquet parts plus the top-level documents) at the pinned HF revision `462fc86c` into owner-only scratch. It will be checked against the dataset's own `SHA256SUMS`.

**Pilot weights:** `pe-fetch-model` is still running.

**Checkpoints:** the director's upload is in progress, with 8 of 12 `.pt` files complete and the 9th streaming. They are not yet verified or used.

**Scratch use:** 892,751 / 1,000,000 files.

**Blockers:**
- the driver bundle, due 29 Dec 12:00 CET;
- a durable storage location;
- the decision on lifting the 1,200-character state truncation for the pilot.

## 2026-12-28 23:50 CET · Check-in 2: both Lean environments built; open-weight pilot prepared (director de5fdff7 §3)

**Environments:** both built and passed their smoke tests (`import Mathlib`; `norm_num`), using 16 CPU cores.
- **Train:** Lean 4.37.0-rc2, Mathlib `0c200c9b`, REPL `7cd717a`.
  - 18,353 build jobs, all replayed from the Mathlib cache.
  - Build time 2 m 44 s; 12 GB and 174k files unpacked.
  - Stored as one 2.97 GB archive, sha256 `b7ad7ee5…`.
- **miniF2F:** Lean 4.24.0 (commit `797c613e`, matching Zahedi's), miniF2F-lean4 `5746b7d6`, Mathlib `f897ebcf`, REPL tag v4.24.0 at `8fff8552`.
  - Every lake package revision matches Zahedi's recorded lock exactly: batteries `8da40b72`, aesop `725ac8cd`, Qq `dea6a336`, proofwidgets `556caed0`, importGraph `d7681268`, LeanSearchClient `99657ad9`, plausible `dfd06ebf`, Cli `91c18fa6`.
  - Build time 6 m 03 s; 9.4 GB and 81k files unpacked.
  - Stored as one 2.92 GB archive, sha256 `6d2b7862…`.
- **Footprint:** 6 files on scratch in total.
- **Roster digests:** the comparison against Zahedi's digests waits for the bundle's roster manifests.

**Open-weight pilot (queued after C1 starts; no pilot search yet)**
- **Rights:** recorded in `reports/prover_euler/RIGHTS.md`. BFS-Prover-V2-7B at revision `533d59fc`, Apache-2.0, base Qwen2.5-Math-7B, not gated. Internal evaluation only.
- **Weights:** download job `pe-fetch-model` submitted. It fetches 15.2 GB of bf16 weights into owner-only scratch, pinned to that revision with per-file SHA-256.
- **Policy wrapper:** draft design in `prover_euler/openweight_pilot_design.md`. It uses the prompt `"{state}:::"`, k = 8, and temperature 1.0, because the card recommends none. The generation limit will be the model's own value, which the card does not give, and will be recorded.
- **Open question for the director / Science:** our encoder sees only the last 1,200 characters of the goal state. Is that an encoder property to lift for the 7B model, or a harness property to keep? I propose lifting it.
- **PutnamBench sample:** skipped. No Lean 4.33.1 / Mathlib `0df444a3` environment exists here, and the rule says to use it only if it already exists.

**Checkpoints:** the director's upload is still running. Nothing will be used until `SHA256SUMS.zahedi` verifies.

**Blockers:** unchanged. The driver bundle is due 29 Dec 12:00 CET. I still need a durable storage location. Science's Euler amendment is needed before any C1 search, and Science's pilot analysis plan before any pilot search.

## 2026-12-28 23:20 CET · Setup check-in 1: workspace, cluster facts, toolchain builds submitted

**State:** setup only, no C1 search. 0 GPUs in use.

**Workspace**
- Separate worktree on `prover-euler`, from `origin/main` at `bb385712`. The shared clone's checked-out branch is untouched.
- Private workspace on scratch, mode 700: `toolchains/`, `logs/`, `jobs/`. Its path lives in a private env file, not in git.
- This session's Slurm jobs are all named `pe-*`. Other jobs under the same Unix user (Codex Euler and other projects) are never touched.

**Cluster facts** (docs.hpc.ethz.ch, read 28 Dec; the homepage reports capacity "severely reduced" by an emergency security maintenance, plus intermittent scratch issues on 14 Dec)
- **GPU flags:** `-A ls_math --gpus=rtx_4090:N`, with `--gres=gpumem:<size>` if needed. RTX Pro 6000 is `pro_6000` (Blackwell, needs CUDA 13 builds, so only with a stated reason). The docs say not to set partitions; Slurm routes by `--time`.
- **Partitions** (from `sinfo`):
  - CPU: `normal.4h`, `normal.24h` (2 d), `normal.120h` (5 d listed);
  - GPU: `gpu.*` and `gpuhe.*` (4 h, 24 h, 120 h);
  - `gpupr`/`cuda13pr` hold the Pro cards.
  - The default `--time` is 1 h. `ls_math` has associations for gpu, gpuhe, gpupr, hpc and bigmem.
- **Scratch:** 2.5 TB and 1,000,000 files per user (soft). No backup. Files older than 15 days are deleted without notice, and changing timestamps is forbidden. So **the checkpoints and every non-regenerable output need a durable copy. Director: where?** Home is too small and `/cluster/work/math` is full.
- **Node-local:** `--tmp=<size>` gives a per-job `$TMPDIR`, wiped at job end.
- **Internet:** compute nodes need `module load eth_proxy`.
- **Login node:** light work only. Compute only through Slurm.
- **Quotas** (`lquota`, 23:05 CET):

  | Area | Space used / soft quota | Files used / soft quota |
  |---|---|---|
  | Home | 40.75 / 45 GB | 260,069 / 450,000 |
  | Scratch | 370.5 GB / 2.5 TB | **936,106 / 1,000,000** |

  This leaves only about 64k files of scratch headroom, shared with Codex Euler. This session adds about 10 files per environment archive.

**Toolchain pins** (public sources, matching Zahedi's records)
- **Training / C1 pool:** Lean `v4.37.0-rc2`, Mathlib `0c200c9b54fe785fbaeea52be8f47c60245788bc`, REPL `7cd717a51e67c03a812db605c9a3478b3c1d6bce`.
- **miniF2F:** `yangky11/miniF2F-lean4` at `5746b7d6c47855ce1294bed87329618ff7f1bc31`, Lean `v4.24.0`, Mathlib `f897ebcf` from its lake manifest, plus a REPL at tag `v4.24.0`, optional because the driver may not use it.

**Toolchain build jobs** (`prover_euler/jobs/build_env.sbatch`, CPU, 16 cores, `--tmp=60g`, 4 h limit, submitted 23:15 CET)
- **Job ids:** `pe-build-train` 26607640 and `pe-build-minif2f` 26607671, both pending on priority.
- **Each job:**
  1. fetches the official Lean release and shallow pinned checkouts, then verifies each revision;
  2. runs `lake exe cache get` and `lake build`, plus a Mathlib smoke test;
  3. writes a manifest of package revisions;
  4. stores the whole environment as **one** `.tar.zst` plus its SHA-256.
- Jobs extract the archive into `$TMPDIR` through `env_extract.sh`.

**Checkpoints:** the director's copy is in progress (about 1 of 12 `.pt` files streaming at 23:07). Verification with `sha256sum -c SHA256SUMS.zahedi` waits until it completes. The directory is owner-only.

**Code:** the search harness is not reimplemented. Waiting for Zahedi's driver bundle, due 29 Dec 12:00 CET through the director. The Python/CUDA environment is planned on Euler's `stack/2025-06` modules plus a venv archived as one file, finalised once the bundle's environment description arrives.

**Blockers**
1. Driver bundle, due 29 Dec 12:00 CET.
2. Durable storage location for checkpoints and results (asked above).
3. Science's Euler amendment to the C1 preregistration (80 GPU-h / 600 CPU core-h, parent re-scoring) before any C1 search.

**ETAs**
- Environment archives: about 1–2 h after the jobs start; queue-dependent.
- Checkpoint verification: when the director's copy completes.
- Hardware comparison (D8-42M s1, 50 Valid targets, seed 41): about 1 h after the bundle is installed.
