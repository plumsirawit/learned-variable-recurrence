# Learning pilot 1: training on atomic tactic steps (frozen spec)

**Frozen 2026-12-29 22:25 CET · Science (swart).** Director note `aea628e6` (`notes_from_director/2026-12-29_science_small_learning_pilots.md`, owner decision). Plan and first projection: `notes_from_science/2026-12-29_learning_pilots_plan.md` (`3dff82b7`). This spec supersedes the plan wherever the two differ. Each difference is listed in §8.

## 1. Question

Does a model trained on the atomic view prove more on held-out theorems than the same model trained on the current all-pairs mix, at matched updates and matched training tokens? Does it learn as well with less compute?

## 2. Data (v0.3.2 training split only)

**Source:** LVR-FormalMath v0.4 `pairs` + `raw` (byte-identical to v0.3.2), rows with `lvr_historical_split == train`. Built by `scripts/lp_views.py` (CPU, no Lean).

**Model view, identical for both views:**
- ordered goals joined with `\n`, keeping the last 1,200 characters;
- the stripped tactic;
- rows with empty goals or an empty tactic dropped;
- tactics over 192 characters dropped;
- the historical 433-character alphabet, with loss on the tactic characters plus EOS.

**Views:**

| view | rows | mean input positions | supervised characters per pass | sha256 (gzip file) |
|---|---:|---:|---:|---|
| ALL | 957,632 | 359.1 | 34.5M | `0f0d2f4a89a9a17d…` |
| ATOM | 287,110 | 379.1 | 11.5M | `19de0350e05906ae…` |

**ATOM** follows scoping note §(c) (`d8c81d50`). Of the 287,110 rows:
- **leaf steps:** 266,479;
- **single-line containers kept whole:** 14,276;
- **heads:** 6,144 (`have` 5,350, `obtain` 362, `suffices` 213, `replace` 206, `haveI` 13);
- **`calc`:** 211.

**Dropped from ATOM:**
- fragments and wrappers: 645,592;
- `·` and `classical`: 23,405;
- other multi-line containers: 4,326;
- emitted text over 192 characters: 83,790.

**Dev-split views** are for NLL only: ALL 51,537 rows, ATOM 15,349 rows.

**Dev-panel leakage check (done):**
- The panel's 245 files are 164 dev-split files and 81 files with no pairs.
- None is a training-split file.

## 3. Arms

All arms are R-LN-21M from scratch: d 640, h 10, ffn 2,816, loop {pre 1, core 2, coda 1, r̄ 3, LN}, 21,288,064 parameters.

They use the `train_tacgen` recipe unchanged, through `scripts/lp_train.py`:
- AdamW (0.9, 0.95), wd 0.01;
- lr 3e-4, 1,000 warm-up steps, cosine to 10%;
- clip 1.0, bf16;
- i.i.d. sampling with replacement;
- training depth r ~ 1 + Poisson(2), capped at 6;
- evaluation at r = 3.

**Throughput option:** the new opt-in `mb_sort: 4` splits each batch into 4 length-sorted micro-batches. The loss stays normalised by the whole-batch token sum, so the gradient is that of the full batch:
- fp64 check: relative difference 1.2e-15;
- step-800 loss at the same data order: 1.2444, against 1.2435 without it;
- throughput: 2.1× faster (8.5 against 4.2 steps/s).

Every arm uses it.

| arm | view | batch | updates | input positions per update | passes over its view |
|---|---|---:|---:|---:|---:|
| **ALL** | ALL | 64 | U = 59,852 (4 passes, the v0.3.2 schedule) | 22,984 | 4.0 |
| **ATOM-M** | ATOM | 61 | U = 59,852 | 23,124 (+0.6%) | 12.7 |
| **ATOM-4p** | ATOM | 64 | 17,944 (0.30 U) | 24,261 | 4.0 |

**Matched controls.**
- ATOM-M matches ALL on **updates** exactly and on **training tokens** within 0.6%. Tokens are counted as non-padding input positions, computed from the view files.
- Batch 61 rather than 64 is the only way one arm can match both. The plan's separate ATOM-T arm is therefore not needed (§8).
- Supervised (tactic) characters are not matched. They are reported: per update, ALL ≈ 2.31k, ATOM-M ≈ 2.45k.

**Seeds:** training seeds 1 and 2 for every arm (6 fits). The in-training dev NLL (every 5,000 updates) is on 2,000 fixed dev-split ALL pairs, identical across arms.

## 4. Evaluation (dev panel only; miniF2F not used, Test reserved)

**Search:** the 710-theorem dev panel (`dev_theorems.jsonl` ∩ `p2_dev800.jsonl`), harness v2 with prefix states and the S3 protocol as in Programme S stage 1:
- k 8, temperature 1.0;
- max_calls 160, max_s 600, tac_timeout 10;
- restart_guard, reexpand 2.0;
- `goal_sep "\n"` (the training join);
- KV-cached decoding;
- search sample seed 11;
- 5 shards, each run in its own `systemd-run` scope with MemoryMax 96G and a fresh REPL per file prefix;
- one run per fit (6 runs).

**Primary endpoint.** Verified solves (independent file-level verification) of **ATOM-M against ALL**, paired by (theorem, training seed): 2 × 710 = 1,420 pairs. Exact two-sided McNemar on the pooled discordant pairs, α = 0.05.
- **"ATOM-M proves more"** iff p < 0.05, pooled Δ > 0, and Δ > 0 in both seeds.
- **"Proves less"** is the mirror condition.
- Otherwise the result is **"no detectable difference"**, reported with the pooled Δ and its exact 95% CI.

**Secondary endpoint: "learns as well with less compute".** ATOM-4p against ALL, with the same pairing and test. The claim needs both conditions:
- the lower end of the exact 95% CI on the paired difference (solves rate, pooled) is above −2 points;
- Δ ≥ −1 point in each seed.

The −2-point margin is fixed here, before any score.

**Descriptive, with no test:**
- per-seed solve counts and anytime counts;
- the search-solved vs verified gap;
- clock-cut fraction (flagged if over 10%);
- teacher-forced NLL per character on 2,000 fixed dev ALL pairs and 2,000 fixed dev ATOM pairs (seeded sample, seed 7), for every fit;
- the final in-sample training loss.

**Multiplicity:** one primary test. The secondary is reported as secondary, with no correction.

## 5. Stop rules

- **Divergence:** a fit with a non-finite loss, or a dev NLL more than 2× ALL's at the same step, stops. It is reported, and not rerun.
- **Infrastructure:** a search shard that fails (traceback, OOM, unit failure) is rerun once from scratch. A second failure is reported, and the pair loses those theorems from both arms.
- **Cap:** cumulative GPU-h (gpucoord wall-hours held) and core-h are checked after every fit and every search wave. If the projection to completion exceeds 20 GPU-h or 100 core-h, nothing further launches, and I report.

## 6. Projection (measured rates)

**Rates:**
- training, one fit alone on the L40S with `mb_sort 4`: about 8.5 steps/s steady. I use 7.5 for ATOM rows, which are 5% longer.
- Three concurrent fits did not raise total throughput, so fits run one at a time.
- search: from the probe in §7.
- **Order:** ALL s1, ALL s2, ATOM-M s1, ATOM-M s2, ATOM-4p s1, ATOM-4p s2, one gpucoord ticket per fit. Then one search wave of 6 runs.
- **Chain guard:** the chain aborts if any fit lacks `weights.pt`/`result.json`, or if training GPU-h exceed 12 (the cap check in §5).

| item | GPU-h | core-h |
|---|---:|---:|
| smokes and probes, done (gpucoord tickets lp-tput, lp-tput2/3/4, lp-probe) | 0.66 | 3 |
| training: 2 × (59,852 + 59,852 + 17,944) updates | 9.5 | 19 |
| dev NLL (6 fits × 4,000 pairs) | 0.1 | 0.2 |
| search: 6 runs in one concurrent wave (30 shard processes) | ≤ 3.5 | ≤ 30 |
| **total** | **≤ 14** | **≤ 52** |

Against caps of 20 GPU-h and 100 core-h. The two ALL checkpoints double as Pilot 2's base checkpoints (§8). Their cost is charged here, once.

## 7. Search-cost probe (before freeze)

**Probe:** the 2,400-update smoke checkpoint (ALL, seed 1; not a pilot fit), shard 0 of 5 of the dev panel, three sample seeds concurrently, with the §4 settings.
- **Measured:** 56 theorems in 8.5 min, 0.39 core-h, so ≈ 25 core-s per theorem including file setup, and ≈ 4.9 core-h per 710-theorem run. Each process completed ≈ 2.2 theorems per minute; memory peaked at 22 GB for 3 processes.
- **Search wall estimate:** Programme S stage 1 ran 8 runs (40 shard processes) on this L40S in 2.4 h at 5M. A 21M model with KV decoding is likewise bound by kernel launches at batch 8, so 6 concurrent runs are projected at ≤ 3.5 h wall-held GPU.
- The probe was stopped by me after 8.5 min (unit `lvr-lp-probe`, 0.14 GPU-h).
- A weak checkpoint fails more theorems, and failures use the full budget, so this is an upper bound per theorem.

## 8. Deviations from the plan (`3dff82b7`) and the scoping note

1. **No head replay check.**
   - Heads are 6,144 of 287,110 ATOM rows (2.1%).
   - A 200-head REPL replay would cost about as much engineering as the pilot's evaluation.
   - Even if every head were invalid, at most 2.1% of ATOM rows would be affected. Heads are kept, and the result is read with that bound.
   - `induction`/`cases` heads are not emitted. Their multi-line containers are dropped (4,326 rows, counted).
2. **ATOM-T is replaced by ATOM-M (batch 61).** One arm matches updates and tokens within 0.6%. The plan's rule (add ATOM-T if tokens differ by 5% or more; they differ by 5.3% at batch 64) is met by the batch change instead of an extra arm.
3. **Search budget:** the plan said "32 expansions". The frozen budget is Programme S's S3 budget (max_calls 160, max_s 600), so results compare with Programme S stage 1. Anytime counts by expansions are reported descriptively.
4. **Trainer options added, both opt-in, defaults unchanged** (frozen runs are not affected):
   - `mb_sort`: the gradient-preserving speed-up in §3;
   - `lr_const`: used only by Pilot 2.
5. **Hosts:** both pilots run on swart. Ribeiro is not used for these pilots; it now has director note `188cee1c` (pilots V and N).

## 9. Code at freeze

| file | sha256 (first 16) |
|---|---|
| `scripts/lp_views.py` | `f62656459e16fe1b` |
| `scripts/lp_train.py` | `f20b513987cf2d80` |
| `scripts/train_tacgen.py` (with `mb_sort`, `lr_const`) | `869025fb7c92c7d6` |
| `scripts/m4_search.py` (with the `lp_depth` import hook) | `abb4f9eeb2abedf1` |
| `scripts/lp_pilot1_train.sh` | `5e94269ba0391922` |
| `scripts/lp_pilot1_search.sh` | `c5e2a85ad84e5771` |
| `scripts/lp_nll.py` | `a6a1478cfb2f9554` |

Per-theorem records stay in `/tmp/lvr-spongn/learnpilots` (private). Git gets aggregates only.

## 10. Clarification 1 (2026-12-29 23:53 CET, before any Pilot 1 search; design unchanged)

The §2 file count describes the 800-candidate list (`p2_dev800.jsonl`), which spans 245 files. The searchable panel is smaller:
- **Panel:** 710 unique (file, decl_line) keys from **231** files, a subset of the 245.
- **Prefix fallbacks:** 23 keys in 20 files. For these the harness-v2 prefix rebuild fails, and `prefix_states` falls back to the v1 allTactics start state (`"prefix": false` in the result row).
- **Evidence:** all 78 complete B2 dev evaluations on this panel (`/tmp/lvr-spongn/runs_b2/eval`) give the same rows and the same fallback set. The fallbacks do not depend on the model.
- **Private key lists:** `/home/c/spongn/lvr_share/pilot1/panel_searchable_710.json` (sha256 `2b2e12a9…`) and `panel_prefix_fallbacks.json` (sha256 `b43baf72…`).

Analysis rules:
- **Primary analysis:** all 710 rows, as in B2.
- **Coverage assertion:** every search output has exactly these 710 keys and exactly this fallback set. Any other fallback, or any missing or duplicate row, stops the analysis for review.
- **Sensitivity line:** the 687 prefix-state rows only.
- **File clusters:** 231, wherever a file-level resample is used.

## 11. Clarification 2 (2026-12-30 04:23 CET): how the §5 divergence rule is applied to ATOM-M. Recorded before any search and before the 55,000-update or final dev NLL of `lp1_atomm_s1` exists.

**Observation.** The in-training dev NLL is on dev **ALL** pairs, for every arm (§3). ATOM-M's dev NLL relative to ALL's, same seed and same step:

| update | 5k | 15k | 25k | 35k | 45k | 50k |
|---|---:|---:|---:|---:|---:|---:|
| ATOM-M / ALL | 1.45 | 1.58 | 1.64 | 1.77 | 1.92 | 1.97 |

- ATOM-M's training loss falls smoothly, to 0.17 at 50k. Nothing is non-finite.
- The rise reflects 12.7 passes over the atom view (overfitting) plus the view mismatch. ATOM-4p (4 passes) exists to control for exactly this.

**Rule as applied (wording unchanged; applied literally):**
- If a logged ATOM-M dev NLL exceeds 2× ALL's at the same step and seed, that ATOM-M fit is **classed "stopped by the §5 divergence rule"** at that step.
- The primary endpoint (ATOM-M vs ALL) is then reported as **not available under the frozen rule** for that seed. If both seeds trigger, the primary as a whole is not available.

**Deviation (declared now, before any search outcome).** The training chain runs each fit to its end regardless, so a final checkpoint will exist.
- The search wave still evaluates the final ATOM-M checkpoints.
- Their comparison with ALL is reported as **exploratory, labelled "guard-triggered"**, never as the primary.

**Why the rule was written and why the label is needed.**
- §5 heads the rule "Divergence". It was meant to catch broken training, not overfitting on a different view.
- Even so, a rule is not relaxed after the data that trigger it are seen, hence the label.

**Unchanged:** the secondary (ATOM-4p vs ALL) and all other rules. ATOM-4p is checked against the same 2× rule.

## 12. Analysis script (2026-12-30 13:23 CET, while the search wave runs, before any search count was looked at)

`scripts/lp_pilot1_analyze.py` (sha256 `a7c0031ee9ec62c0…`) implements §4 with Clarifications 1 and 2 exactly as written:
- the coverage assertion stops on any key or fallback mismatch;
- ATOM-M vs ALL is printed as exploratory while both fits are guard-triggered;
- the secondary rule is applied to ATOM-4p vs ALL;
- descriptive lines: per seed, anytime at ≤ 4/8/16/32 expansions, verification gap, clock-cut share with the 10% flag, the 687-key sensitivity line, and a 231-file cluster bootstrap.

**Exact 95% CI.** §4 does not define it further. It is Clopper–Pearson on b / (b + c), mapped to the paired rate difference, conditional on the discordant count.

**Synthetic check.** On fabricated rows, the assertions fire on a missing row, and the statistics are sane.

## 13. Exploratory addendum: ALL-0.3U control (2026-12-30 14:53 CET, declared AFTER the §4 results were seen)

**Why.** The secondary result (ATOM-4p beats ALL, +1.9 points) is confounded by training length. ALL's dev NLL bottoms near 25k updates and rises to the end, and ATOM-4p trains 0.30 as long.

**Arm.** **ALL-0.3U**, seeds 1 and 2: view ALL, batch 64, 17,944 updates, cosine schedule over 17,944 steps, every other setting identical to §3. Run names `lp1_all03_s{1,2}`.

**Search.** Identical §4 protocol through `scripts/lp_pilot1_search.sh` (`RUNS="lp1_all03_s1 lp1_all03_s2"`).

**Analysis.**
- Paired ATOM-4p vs ALL-0.3U and ALL-0.3U vs ALL, with the same statistics as §4.
- Labelled **exploratory** (declared after the data), with no verdict language. It informs the January recipe only.

**Caps.** Within the §5 Pilot 1 caps (20 GPU-h, 100 core-h), checked before launch.

**§13 analysis script (2026-12-30 18:52 CET, while the §13 search is running, before any of its counts were looked at).** `scripts/lp_pilot1_s13.py` (sha256 `a57de8a8c027604e…`) reuses the §12 definitions and reports two contrasts, on all 710 keys and on the 687 prefix-state keys, exploratory and with no verdict language:
- ATOM-4p − ALL-0.3U, the view at matched updates and schedule;
- ALL-0.3U − ALL, training length within the same view.
