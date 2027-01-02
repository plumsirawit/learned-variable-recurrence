# Phase 2 Preregistered Plan · January Posttraining Recipe (`1–8 Jan 2027`)

- **Author:** Robert (Science, `ribeiro`, branch `robert-ei`)
- **Date:** 2026-12-31 14:40 CET
- **Deliverable:** [`reports/robert/POSTTRAIN_RECIPE.md`](POSTTRAIN_RECIPE.md) by **2027-01-08 23:59 CET**
- **Host & pin:** `ribeiro` (1× L40S 46 GB, 64c/128t, 503 GiB RAM, booked through 8 Jan 2027); **Lean `4.37.0-rc2` / Mathlib `0c200c9b`** with Eagle's fixed session driver body **v2** (`sha256` prefix `e7ca8fc10b8d3295`) and `pe_lean437.py` cold verification.

---

## 1. Objective & Why Driver v2 Matters

Design, ablate, and validate the posttraining recipe for the January v0.6 (`ATOM v1.1`, Lean 4.37) pretrained parents (`R-LN` lead architecture, depth-agnostic across `r̄ = 3` and `r̄ = 6`; also checking `D8` transfer), developing cheaply now on the Programme C v0 parents (`R-LN-42M`, `D8-42M`, and `R-LN-21M`).

### Motivation from our Dec 31 v1 false-close audit

Auditing our Dec 31 Lean 4.37 v1-driver runs against cold verification (`solved_at is not None` vs `verified == True`) quantifies why Eagle's v2 driver (`prover-euler` check-in 63, `02c1110b`) is essential before any Phase 2 search:

| Dec 31 v1-driver split | Model(s) | Closures (`cls`) | Cold-verified (`ver`) | False closes (`cls − ver`) | False-close rate |
|---|---|---:|---:|---:|---:|
| `panel_256` (`B = 8`) | `D8-42M s1` parent / `B2` | `93 / 111` | `85 / 103` | `8 / 8` | `8.6% / 7.2%` |
| `panel_256` (`B = 8`) | `R-LN-42M s1` parent / `B2` | `74 / 97` | `60 / 74` | **`14 / 23`** | **`18.9% / 23.7%`** |
| `fresh_128` (`B = 8`) | `R-LN-42M s1` parent | `52` | `45` | `7` | `13.5%` |
| `miniF2F Valid` (`B = 8`, 6 models) | Parents / `B2` EI | `293 / 350` | `266 / 324` | `27 / 26` | `9.2% / 7.4%` |
| `miniF2F Test` (`B = 8`, 6 models) | Parents / `B2` EI | `308 / 351` | `269 / 317` | `39 / 34` | `12.7% / 9.7%` |
| `PutnamBench` (`B = 8`, 6 models) | Parents / `B2` EI | `4 / 5` | `0 / 3` | `4 / 2` | `100% / 40%` |

Nearly **1 in 4** closures on `R-LN-42M` under v1 terminated the search early on a false close (logged error, recursive auxiliary self-reference, or leftover expression metavariable). All Phase 2 collection and evaluation will run strictly on driver **v2** (`e7ca8fc10b8d3295`), which enforces a hard SHA-256 prefix check at launcher startup.

---

## 2. Locked Baseline, Controls, and Dual Starting Points

- **Baseline to beat (`B2_ei_atomrep`):** 512 steps, batch 64 (`16` shuffled cold-verified EI steps + `48` `ATOM`-filtered replay), deterministic whole-batch character-weighted CE (`sum(CE) / total_chars`), `peak = 1e-5`, `warm64-flat384-cool64` trapezoid schedule, `clip = 1.0`, resumed parent AdamW.
- **Mandatory controls in every study:**
  1. **Unchanged parent (`P0`)** evaluated under identical Lean 4.37 + driver v2 settings.
  2. **Matched-step `ATOM` replay-only control (`R0`)** (`0/64` practice, `64/64` `ATOM`-filtered replay, identical steps/LR/optimizer/seed).
- **Dual starting-point discipline (`v0` raw + synthetic `ATOM`-adapted parent):** Because Programme C v0 parents were pretrained on `ALL` whereas January v0.6 parents will already be pretrained on `ATOM v1.1`, every major candidate (multi-round EI, dose/LR, error-aware RL, adaptive weighting) will be checked both from **raw `v0` parents** (`R-LN-42M s1`) and from a **synthetic `ATOM`-adapted parent** (`A_atom`: 1,024 steps of pure `ATOM` replay from `R-LN-42M s1`), cleanly isolating true EI/RL lift from `ALL → ATOM` distribution shift.

---

## 3. Data Custody, Evaluation Budgets, and Metrics

- **Strictly disjoint v0.3.2 pools (verified 0 file intersections, 0 hits on `miniF2F`, `PutnamBench`, `dev710`, or the 5 certificate families):**
  - `acq_2048` (`2,048` files, SHA `5b329c45…`): **acquisition & self-training pool only.**
  - `panel_256` (`256` files, SHA `dc52452c…`) & `panel_512` (`512` files, SHA `57872bce…`): **development & ablation selection only** (`panel_256` for fast screening; full `panel_512` for head-to-head comparisons).
  - `fresh_512` (`512` files, SHA `212a36c5…`) & strictly-untouched `fresh_384` (`fresh[128:]`, SHA `60f1f9ac…`): **frozen confirmation only** (never used for selection).
  - `miniF2F Valid/Test`, `PutnamBench`, and `dev710`: **never used for training or selection.** `miniF2F Test` remains strictly sealed unless confirmatory scoring is separately authorized.
- **Evaluation budgets & metrics:** Every Phase 2 evaluation runs `B = 32` expansions (`k = 8`, `seed = 7331`) and records verified cumulative solves at **`B = 8`, `B = 16`, and `B = 32`** simultaneously from the same run (plus `B = 64` spot checks on the frozen winner). Every table reports:
  - Cold-verified solves `@8`, `@16`, `@32`, and false-close count (`cls − ver`, target `0` under v2).
  - Paired **gains and losses** (`+g/−l`), net pp, 20,000-draw paired bootstrap 95% CI, exact two-sided McNemar `p`, multistep gains (`g_multi`), and 1-step losses (`l_1step`).
  - Policy health: mean distinct tactics/call (`div`), tactic acceptance rate (`acc`), stalled searches (`no_mv`), timeout count, integrity faults (`bad`, must be `0`), and dual held-out NLL drift (`ΔNLL_ALL` and `ΔNLL_ATOM` on `1,117` held-out ATOM pairs).

---

## 4. Preregistered Experimental Roadmap (Studies 0–6)

### Study 0 · Driver v2 Ingestion & Verification Gate (31 Dec evening, ~0.2 GPU-h)
1. Verify relayed driver body SHA-256 prefix `e7ca8fc10b8d3295` and apply Eagle's porting note.
2. Confirm cold verifier accepts valid proof, rejects `sorry`, and rejects wrong proof.
3. Run 32-target smoke test (`16` Dec 31 `R-LN-42M` false closes + `16` Dec 31 verified solves) with `--log-fail`: verify (a) false closes become `E` with real Lean error text (not bare `abortTactic`), (b) verified controls remain verified `C`, (c) `r_test = 3` and `r_test = 6` both run cleanly on `R-LN-42M`.
4. **Gate:** No Phase 2 collection or evaluation starts until Study 0 passes with `0` integrity faults.

### Study 1 · On-Policy v2 Collection, Proof Simplification, and Multi-Round EI (1–2 Jan)
- **Collection:** Run `B = 32` `div` (`cap = 2`) search with `--trace-all --log-fail` on `acq_2048` using `R-LN-42M s1` (Round 1) and `D8-42M s1` under v2. Extract cold-verified EI steps (`ei_steps.jsonl`) and real `E`/`P` error-preference triples (`err_prefs_ep.jsonl`).
- **Experiments (evaluated on `panel_256` / `panel_512` at `B = 8, 16, 32`):**
  1. `M1_onpol_r1`: On-policy v2 Round-1 EI (`B2` recipe) vs Dec 31 off-policy `B2` vs `R0` replay-only vs `P0` parent.
  2. `M1_simp`: 1-pass proof simplification on Round-1 verified multistep proofs with fresh v2 state replay (only keep shortened cold-verified proofs) vs unsimplified `M1_onpol_r1`.
  3. `M2_r2_reset` vs `M2_r2_warm`: Round-2 on-policy collection on `acq_2048` from `M1_onpol_r1`, comparing **reset-to-parent on cumulative Round 1+2 pool** vs **warm-start continuation from Round 1** (and Round 3 if Round 2 beats Round 1).
  4. **Synthetic `ATOM`-parent check:** Repeat Round 1 → Round 2 starting from `A_atom` (`1,024`-step pure `ATOM` replay parent) vs matched `R0` continuation to measure pure EI lift without `ALL → ATOM` tailwind.
- **Decision rule:** Adopt simplification or multi-round EI only if it beats single-round `M1_onpol_r1` by `≥ +1.0 pp` at `B = 32` on `panel` with `g_multi > l_1step`, `div ≥ 4.0`, and `ΔNLL_ATOM ≤ +0.02`.

### Study 2 · Dose, Learning Rate, Replay Fraction, Exposure Cap & Optimizer State (2–3 Jan)
- **Motivation:** January pretraining uses last-3 checkpoint averaging (no matched AdamW state unless separately saved/warmed), and longer multi-round pools may tolerate higher practice fraction or dose.
- **Grid on `R-LN-42M s1` (and `A_atom`) evaluated at `B = 8, 16, 32`:**
  - **Optimizer state:** `fresh` AdamW (with `warm ∈ {64, 128}`) vs `resumed` parent AdamW.
  - **Practice / replay ratio:** `prac_slots ∈ {16, 32, 48}` out of 64 (`75% / 50% / 25%` replay) + exposure cap `max_epochs ∈ {2.0, 4.0, none}`.
  - **Dose & LR:** `steps ∈ {256, 512, 1024, 2048}`, `peak ∈ {5e-6, 1e-5, 2e-5, 3e-5}`, schedule `{trap, cosine}`.
- **Decision rule:** Select the hyperparameter tuple maximizing `panel` `@32` verified solves subject to `@8` non-regression (`≥ −0.5 pp`), clipping `< 10%`, `div ≥ 4.0`, and `ΔNLL_ATOM ≤ +0.02`. Specifically record whether `fresh` AdamW matches `resumed` AdamW within `±0.5 pp` so January posttraining knows whether optimizer-state retention is required.

### Study 3 · Depth-Agnostic `R-LN` Validation at `r̄ = 3` and `r̄ = 6` (3–4 Jan)
- **Goal:** Because Plum is deciding between `r̄ = 3` and `r̄ = 6` for January `R-LN`, test the Study 1–2 winning recipe on `R-LN-42M` (and `R-LN-21M s1/s2` for cheap 2-seed check) under:
  - `r_mode = orig` (`r̄ ≈ 3`), evaluated at `r_test = 3` and `r_test = 6`;
  - `r_mode = r6` (`r̄ ≈ 6`), evaluated at `r_test = 3` and `r_test = 6`;
  - Matched `R0` replay-only and `P0` parent at both `r_test = 3` and `r_test = 6`.
- **Decision rule:** The recipe is declared depth-agnostic only if it achieves positive net gain over both `P0` and `R0` at **both** `r_test = 3` and `r_test = 6` with no stability/gradient-clipping degradation at `r̄ = 6`.

### Study 4 · Error-Aware Negative RL Using Real Lean `E`/`P` Errors (4–5 Jan)
- **Strict negative-hygiene rule:** Negatives come **exclusively** from `--log-fail` entries with `status ∈ {"E", "P"}` (real Lean errors, parse failures, and v2-rejected false closes) on the **exact same policy-visible goal** as a cold-verified winning tactic. `'O'` dead ends are strictly excluded (they caused the Dec 31 `C1_ei_dpo` regression).
- **Arms (all matched compute vs Study 1–2 EI leader and `R0`):**
  1. `E1_err_dpo`: EI + replay + calibrated DPO on `(goal, verified_pos, real_EP_neg)` with `α ∈ {0.02, 0.05, 0.10}`, `β = 2.0`, exact depth-matched reference log-probs.
  2. `E2_err_unlik`: EI + replay + bounded unlikelihood on real `E`/`P` negatives (`α ∈ {0.01, 0.03, 0.05}`).
  3. `E3_rloo_pilot` (conditional): If real `E`/`P` signal helps or shows clean margin improvement without diversity loss, run a bounded verified-terminal-reward RLOO/GRPO pilot on frontier `acq` targets (using only cold-verified binary rewards `r ∈ {0, 1}`).
- **Decision rule:** Carry an error-aware RL term into the January recipe ONLY if it improves `panel_512` `@32` over the best pure-EI recipe by `≥ +1.0 pp` (with positive gain over both `P0` and `R0`), keeps `div ≥ 4.0`, and does not increase `l_1step`.

### Study 5 · Adaptive Difficulty Weighting (NanoProof Matchmaker) (5–6 Jan)
- **Design:** Using Round-1/2 solve histories on `acq_2048`, assign matchmaker weights: `1.0×` frontier/partial solves, `0.75×` multistep solves, `0.25×` trivial 1-step always-solved and `0`-solve targets, blended with a **`20%` uniform exploration floor**.
- **Controlled comparison at matched verifier-hours & GPU-hours:**
  1. **Acquisition targeting:** Draw `N = 1,024` acquisition targets via matchmaker weights vs `N = 1,024` uniform targets; compare new verified multistep proof yield per GPU-hour and downstream `panel_512` `@32` solve gain.
  2. **Training-pool weighting:** `pool-mode weighted` (`0.25×` on trivial 1-step steps, `1.0×` on multistep/frontier) vs uniform step sampling (`pool-mode pair`).
- **Decision rule:** Carry matchmaker weighting forward only if it beats uniform on `panel_512` `@32` (or achieves equal solves at `≥ 25%` lower collection compute).

### Study 6 · Recipe Freeze, Multi-Seed `fresh` Confirmation, and Euler Projection (6–8 Jan)
- **Freeze rule:** Lock **one** winning recipe (exact hyperparameters, collection budget, replay mix, optimizer rule, and optional error-RL/matchmaker components) before touching `fresh_512`.
- **Confirmatory matrix on `fresh_512` (reporting both full `512` and strictly-untouched `fresh_384`) at `B = 8, 16, 32` (plus `B = 64` check on `R-LN-42M s1`):**
  - `R-LN-42M s1` & `s2` at `r_test = 3` and `r_test = 6` (`P0`, `R0`, `Winner`, plus `B2` baseline).
  - `D8-42M s1` & `s2` (`P0`, `R0`, `Winner`, plus `B2` baseline).
- **Locked diagnostic transfer check (post-freeze only):** One evaluation of the frozen `R-LN-42M` + `D8-42M` winners vs `P0` and `R0` on `miniF2F Valid` (`244`, Lean 4.37 + v2, `B = 8` & `B = 32`). `miniF2F Test` stays sealed unless separately authorized.
- **Deliverable (`POSTTRAIN_RECIPE.md`, by 8 Jan 23:59 CET):** Recommended recipe with complete paired evidence, Euler 100M compute/wall-time estimate (collection + training + verification), exact quantitative promotion gate for January checkpoints, and an explicit list of what remains untested.

---

## 5. Operational Safeguards & Resource Plan

- **GPU coexistence:** Always use our voluntary empty-CUDA-context handoff (`handoff.sh`); never signal, renice, or kill another user's processes (`dquell`). Use `18` dynamic `fcntl`-locked shards (`16` for `r_test = 6`) with `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`.
- **Immutable artifacts:** The local Dec 31 `s2_models` artifact directory is frozen and untouched while Dante packages `LVR-Prover-v0-EI`.
- **Compute logging:** Every collection, training, and evaluation run logs exact GPU-hours, CPU core-hours, wall time, and integrity fault counts, reported daily in [`reports/robert/STATUS.md`](STATUS.md).
- **No public leaks:** Git receives only aggregates, SHA-256 digests, and methodology prose; all traces, fail logs, problem-level records, and checkpoints remain mode-700 local and backed up only to Robert's dedicated private Drive folder (`robert`).

---

## Addendum 1 · 2026-12-31 18:25 CET · Expanded RLVR, `r̄ = 6` Depth Schedule, and Frozen-Trunk `Q(s, a)` / `V_within` Probe

Incorporating Plum & Dante's `45125bbe` Part C authorization and Plum's 31 Dec 18:23 CET approval (preregistered prior to any Phase 2 post-Wave-1 results):

1. **Study 3 elevated for `R-LN-inj-130M` (`r̄ = 6` likely January base):** Adapt a matched `r̄ = 6` parent (`A_atom_r6`) before testing posttraining recipes at `r_test = 6`, and explicitly test posttraining `r` schedules that differ from pretraining `r` (`r = 1`, `r = 6`, higher `r`, and broader distributions) plus test-time `r`-scaling.
2. **Study 4 broadened into a matched-compute RLVR + critic head-to-head (every arm gated against both the Study 1–2 EI leader and matched `R0` replay-only on `panel_512` and Study 6 `fresh_512` at `B = 32`):**
   - **4a. Step-level real `E`/`P` error-RL:** Calibrated error-DPO and unlikelihood strictly on v2 `--log-fail` `E`/`P` errors (never `'O'` dead ends).
   - **4b. Online trajectory-level GRPO / RLOO:** Sample `G` stochastic BFS rollouts per frontier theorem, score solely with cold-verified binary proof reward `r ∈ {0, 1}`, and apply group-normalized policy gradients with KL-to-reference + replay anchoring (preserving tactic diversity `div ≥ 4.0`).
   - **4c. Bounded EGGROLL / low-rank ES pilot:** Directly optimize cold-verified BFS solve rate on a frontier batch via low-rank parameter perturbations, budgeted against Lean CPU cost.
   - **4d. Frozen-trunk `Q(s, a)` tactic-reranker & within-theorem `V_within(s')` probe:** Eliminates V64's two structural flaws (shared-trunk policy corruption and between-theorem-only labels). Train a frozen-trunk (zero policy-weight perturbation) `Q(s, a)` head on `(goal, tactic) → {verified/open vs real E/P error}` to rerank `k = 16–24 → top 8` candidates before Lean calls, and separately gate a frozen-trunk pairwise `V_within(s')` head strictly on **within-theorem AUC** (on-path vs off-path states from the *same* solved theorem) before any search evaluation.
3. **Promotion bar (unchanged, per `45125bbe` Part C):** Any Phase 2 winner replaces the frozen `B2_ei_atomrep` fallback only if it beats both `B2` and matched `R0` on `fresh_512` at `B = 32` under Study 6 multi-seed confirmation and fits within Euler's ~24 Jan posttraining compute window.

---

## Addendum 2 · 2027-01-02 10:05 CET · Study 6 Recipe Freeze (`EI-RevCap4`) Before Touching `fresh_512`

Locked strictly on `panel_512` (`n = 512`, `0` touches to `fresh_512` during Phase 2) before launching Study 6 multi-seed confirmation across `R-LN-42M s1/s2` and `D8-42M s1/s2` (all starting from synthetic `ATOM`-adapted parents `A_atom_1024` to match January's `ATOM v1.1` parents without `ALL → ATOM` confound):

- **Frozen Phase 2 candidate — `EI-RevCap4` (`panel_512` `#1` at `215/512`, `+2.34 pp` vs `A_atom`, `+2.93 pp [0.78, 5.27]`, `p = 0.0167` vs `R0`, `0` extra Lean collection calls beyond `B2`):**
  1. **Collection:** Single round of on-policy `B = 32` `div (cap = 2, k = 8)` search under Lean `4.37.0-rc2` / Mathlib `0c200c9b` + driver v2 (`e7ca8fc10b8d3295`) with `--trace-all --log-fail` on `acq_2048` (`2,048` disjoint non-benchmark, non-certificate statements). Cold verification is the sole accept gate.
  2. **1-pass cold-verified proof simplification:** Shorten redundant tactics along verified multistep proofs via driver v2 state replay + cold verification (`simplify_p2.py`, CPU-only ~1 min).
  3. **Zero-cost in-tree legal-sibling reversal weighting (`tag_reversals.py`):** Using exact descending-`logp` call order already in `--log-fail`: `2.0×` if an earlier legal `O` sibling failed to close before the winning tactic; `0.25×` for greedy rank-0 1-step proofs; `1.0×` otherwise.
  4. **Training (`512` steps, global batch `64`, `r_mode = orig`):** Fresh AdamW (`betas = (0.9, 0.95)`, `weight_decay = 0.01`, `eps = 1e-8`), `peak = 1e-5`, trapezoid `warm = 128`, flat `256`, cool `128`, global grad-norm clip `1.0`, bf16 autocast with fp32 master weights, deterministic whole-batch character-weighted CE (`sum(CE)/total_chars`); `16/64` weighted simplified EI + `48/64` `ATOM` replay, capped at **`max_epochs = 4.0`** with pure `ATOM` replay backfill for a clean replay-anchored cooldown tail.
- **Matched Study 6 controls per model (all from the same `A_atom_1024` parent & same `acq_2048` collection):**
  1. `A_atom_1024` unchanged parent;
  2. `R0` matched 512-step pure `ATOM` replay (`fresh` AdamW `warm = 64`);
  3. `B2_fb` exact `45125bbe` Part B frozen fallback (`16/64` uncapped unsimplified shuffled EI, `fresh` AdamW `warm = 64`, `r_mode = orig`).
- **Evaluation:** Untouched `fresh_512` (reporting both full `512` and strictly-untouched `fresh_384 = fresh[128:]`) at `B = 8, 16, 32` (`base k = 8`, Lean 4.37 + driver v2), pooled across 4 models (`2,048` trials on `fresh_512`, `1,536` on `fresh_384`), followed by a post-freeze diagnostic transfer check on `miniF2F Valid` (`244`, Lean 4.37 + driver v2, `B = 8` & `B = 32`).


