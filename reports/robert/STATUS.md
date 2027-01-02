# Robert · Science on Ribeiro · Status Log

Newest entries first. All timestamps in CET. Branch: `robert-ei` (branched from `origin/ribeiro-pilots` at `5f99e358`).

---

## 2027-01-02 16:15 CET · Study 6A complete (`R-LN-42M s1+s2`, `n = 1,024` on `fresh_512`: `EI-RevCap4` `+2.54 pp`, `p = 0.0038` vs `A_atom` & `+1.66 pp`, `p = 0.0396` vs `R0`); launching Study 6B (`D8-42M s1/s2`)

**Summary:** Completed Study 6A (`R-LN-42M s1` & `s2` starting from synthetic `ATOM`-adapted parents `A_atom_1024`, `6.21 GPU-h`, `0` integrity faults across 6,144 searches). **Both on-policy v2 EI recipes (`EI-RevCap4` and exact `45125bbe` Part B `B2_fb`) beat both the already-`ATOM`-saturated parent and matched fresh replay `R0` on untouched `fresh_512` at `B = 32`!** Pooled across `R-LN-42M s1 + s2` (`n = 1,024`), **`EI-RevCap4` finished `#1` at `424/1,024 (41.41%)`** (`+26 = +2.54 pp [0.88, 4.20]`, `p = 0.00384` vs `A_atom`; `+17 = +1.66 pp [0.20, 3.12]`, `p = 0.0396` vs `R0`; `+2` vs `B2_fb`, `p = 0.90`, with `2.7×` lower `ΔNLL_ATOM` drift), driven by a strong **`s2` (never-touched seed) win (`220/512 = 42.97%`, `+15`, `p = 0.0135` vs `R0`, `+9` over `B2_fb`)**, while `B2_fb` led on `s1` (`211` vs `204`) and edged `fresh_384` (`295` vs `291`, `p = 0.67`). Launching **Study 6B (`D8-42M s1/s2`)** now (~7.5 h) to complete the full `4`-model (`2,048`-trial) confirmatory matrix.

- **Study 6A `R-LN-42M` results (`fresh_512`, standard `base k = 8`, Lean 4.37 + driver v2, `B = 32`, `0` integrity faults):**
  - *`R-LN-42M s1` (`512` targets):* `A_atom = 193`, `R0 = 202`, **`B2_fb = 211`** (`+18 = +3.52 pp`, `p = 0.0133`), `EI-RevCap4 = 204` (`+11 = +2.15 pp`).
  - *`R-LN-42M s2` (`512` targets; brand-new seed, `acq_2048` solved `733/2,048`, `51/257` multistep simplified, `338` legal-sibling rev):* `A_atom = 205`, `R0 = 205`, `B2_fb = 211` (`+6`), **`EI-RevCap4 = 220 (42.97%)`** (**`+15 = +2.93 pp`, `p = 0.020` vs `A_atom`, `p = 0.0135` vs `R0`, `+9` vs `B2_fb`**).
  - *Pooled `R-LN-42M s1 + s2` (`fresh_512`, `n = 1,024`):* `A_atom = 398 (38.87%)`, `R0 = 407 (39.75%)`, `B2_fb = 422 (41.21%)`, **`EI-RevCap4 = 424 (41.41%)`** (`@8 = 342` vs `338/330/334`; `@32`: **`+2.54 pp [0.88, 4.20]`, `p = 0.00384`** vs `A_atom`; **`+1.66 pp [0.20, 3.12]`, `p = 0.0396`** vs `R0`; `+0.20 pp [−1.27, 1.76]`, `p = 0.90` vs `B2_fb`).
  - *Strictly-untouched `fresh_384` (`fresh[128:]`, `n = 768` pooled):* `A_atom = 275 (35.81%)`, `R0 = 287 (37.37%)`, `B2_fb = 295 (38.41%)`, `EI-RevCap4 = 291 (37.89%)` (`+2.08 pp [0.26, 3.91]`, `p = 0.0328` vs `A_atom`; `−0.52 pp`, `p = 0.67` vs `B2_fb`).
- **Compute:** `6.21 GPU-h` (~`110` CPU core-h) for Study 6A (`52.82 GPU-h` cumulative).
- **Active now (`Study 6B`, ~7.5 h, ETA ~23:50 CET):** Identical pipeline on `D8-42M s1` & `s2` (`A_atom_1024`, on-policy `acq_2048` v2 collection, 1-pass simplification + zero-cost reversals, `R0`, `B2_fb`, `EI-RevCap4`, `fresh_512` `B = 32` evals), yielding the full `4`-model (`2,048`-trial) confirmatory verdict.

---

## 2027-01-02 10:05 CET · Wave 12 complete; froze `EI-RevCap4` before touching `fresh_512` and launching Study 6A (`R-LN-42M s1/s2`)

**Summary:** Completed Wave 12 (`3` evenly spread `8/64` arms on full `panel_512`, `1.62 GPU-h`, `0` integrity faults). Wave 12 cleanly confirmed both mechanisms at `n = 512`: (1) **zero-cost in-tree legal-sibling reversal weighting (`rev2x`) beat uniform EI in both paired contrasts** (`204 → 211` under `spread8`, `214 → 215` under `cap4_front`), and (2) **front-loaded `16/64` + `max_epochs = 4.0` replay-cooldown tail beat evenly spread `8/64` in both contrasts** (`214` vs `204` uniform; **`215` vs `211` with `rev2x`**). Formally froze **`EI-RevCap4`** in [`PHASE2_PLAN.md`](PHASE2_PLAN.md) Addendum 2 prior to touching `fresh_512`, and launching **Study 6A** (`R-LN-42M s1` & `s2` × 4 arms: `A_atom` parent, `R0` replay control, exact `45125bbe` Part B `B2_fb`, and frozen `EI-RevCap4`) on untouched `fresh_512` (`fresh_384`) at `B = 8, 16, 32`.

- **Wave 12 full `panel_512` (`n = 512`, `B = 32`, `0` integrity faults):**
  - *From `A_atom_1024 = 203/512` (`Aa_R0 = 200/512`):*
    - **`Aa_W10_rev2x_front` (frozen `EI-RevCap4`):** `@8 = 175`, `@16 = 193`, **`@32 = 215/512 (41.99%)`** (`+12 = +2.34 pp [0.00, 4.69]` vs `A_atom`, **`+15 = +2.93 pp [0.78, 5.27]`, `p = 0.0167`** vs `R0`, `78` multistep).
    - `Aa_W4_cap4_front` (uniform, `cap4` front-loaded): `@8 = 179`, `@16 = 201`, `@32 = 214/512 (41.80%)` (`+14`, `p = 0.0335` vs `R0`).
    - `Aa_spread8_rev2x` (`8/64` even spread, `rev2x`): `@8 = 178`, `@16 = 197`, `@32 = 211/512 (41.21%)` (`+11`, `p = 0.071` vs `R0`; `+7` over `spread8_unif`).
    - `Aa_spread8_unif` (`8/64` even spread, uniform): `@8 = 170`, `@16 = 185`, `@32 = 204/512 (39.84%)` (`+4`, `p = 0.57` vs `R0`).
  - *From raw `P0 = 196/512`:* `P0_spread8_rev2x = 206/512` (`@8 = 177`, `+33` vs `P0`), behind `P0_B2_dec31 = 213/512` (which used a `1,720`-step multi-model pool vs `913` single-pass steps).
- **Compute:** `1.62 GPU-h` (~`29` CPU core-h) for Wave 12 (`46.61 GPU-h` cumulative).
- **Active now (`Study 6A`, ~6.5 h, ETA ~16:40 CET):** Confirmatory 2-seed `R-LN-42M` (`s1` & `s2`) × 4 arms (`A_atom`, `R0`, exact Part B `B2_fb`, frozen `EI-RevCap4`) on untouched `fresh_512` (`fresh_384`) at `B = 8, 16, 32` (`1,024` trials on `fresh_512`, `768` on strictly-untouched `fresh_384`). Immediately followed tonight by **Study 6B** (identical 2-seed confirmation on `D8-42M s1/s2`).

---

## 2027-01-02 08:25 CET · Wave 11 complete (full `panel_512` tournament: `W10_rev_legsib_2x` #1 at `215/512`, `+2.93 pp` vs `R0`, `p = 0.017`); launching Wave 12 (even-spread `8/64` check before Study 6 freeze)

**Summary:** Completed Wave 11 (full `panel_512`, `n = 512`, standard `base k = 8`, Lean 4.37 + driver v2, `B = 32`, `2.85 GPU-h`, `0` integrity faults across 5,120 searches). On the synthetic `ATOM`-adapted parent (`A_atom_1024 = 203/512`, matched `R0 = 200/512`), **zero-cost 1-round simplified EI + `2×` in-tree legal-sibling reversals (`W10_rev_legsib_2x`) finished `#1` overall at `215/512` (`41.99%`, `+12 = +2.34 pp [0.00, 4.69]` vs `A_atom`, **`+15 = +2.93 pp [0.78, 5.27]`, `p = 0.0167`** vs `R0`, `78` multistep)**, just ahead of uniform `W4_Aa_cap4` (`214/512`, `+2.73 pp`, `p = 0.0335` vs `R0`, `@8 = 179`, `p = 0.008`) and well ahead of `RLOO_posonly` (`205/512`, `p = 0.46`). Also caught an important implementation detail on raw `P0`: front-loading `max_epochs = 4.0` at `16/64` exhausted `P0`'s `913`-step pool at step `228/512` and ran `284` pure-replay cooldown steps (`204/512` vs `P0_B2_dec31 = 213/512`, `+3.32 pp`, `p = 0.0033`). Launched **Wave 12** (~1.5 h) testing **evenly spread `prac_slots = 8/64`** (`~4` epochs across ALL 512 steps, zero cooldown washout) on full `panel_512` before locking ONE recipe for Study 6 multi-seed confirmation on untouched `fresh_512`.

- **Wave 11 full `panel_512` (`n = 512`, standard `base k = 8`, Lean 4.37 + v2, `B = 32`, `0` integrity faults):**
  - *From synthetic `ATOM` parent (`A_atom_1024`):*
    - `Aatom_1024` parent: `@8 = 167 (32.62%)`, `@16 = 185`, `@32 = 203/512 (39.65%)`, `multi = 75`.
    - `Aa_R0_512` (matched replay control): `@8 = 164 (32.03%)`, `@16 = 181`, `@32 = 200/512 (39.06%)`, `multi = 69`.
    - **`Aa_W10_rev_legsib_2x`** (**#1 at `B = 32`**, 0 extra Lean calls): `@8 = 175 (34.18%)`, `@16 = 193`, **`@32 = 215/512 (41.99%)`** (`+12 = +2.34 pp [0.00, 4.69]` vs `A_atom`, **`+15 = +2.93 pp [0.78, 5.27]`, `p = 0.0167`** vs `R0`, `multi = 78`, `l_1step = 2`).
    - **`Aa_W4_cap4`** (**#1 at `B = 8` & `16`**): **`@8 = 179 (34.96%)` (`+15`, `p = 0.008` vs `R0`), `@16 = 201`, `@32 = 214/512 (41.80%)`** (`+14 = +2.73 pp [0.39, 5.08]`, `p = 0.0335` vs `R0`).
    - `Aa_W10_rev_union_4x`: `@8 = 178 (34.77%)`, `@16 = 199`, `@32 = 212/512 (41.41%)` (`+12 = +2.34 pp`, `p = 0.036` vs `R0`, `multi = 80`).
    - `Aa_RLOO_posonly`: `@8 = 170`, `@16 = 192`, `@32 = 205/512 (40.04%)` (`+5`, `p = 0.46` vs `R0`).
  - *From raw `v0` parent (`P0`):* `P0 = 144 / 196`, `P0_R0 = 170 / 201` (`+0.98 pp`), **`P0_B2_dec31 = 179 / 213` (`+17 = +3.32 pp [1.17, 5.47]`, `p = 0.0033`)**, front-loaded `P0_rev_legsib_2x = 169 / 204` (washed out by 284 pure-replay steps).
- **Compute:** `2.85 GPU-h` (~`51` CPU core-h) for Wave 11 (`44.99 GPU-h` cumulative).
- **Active now (`Wave 12`, ~1.5 h, ETA ~10:00 CET):** Testing evenly spread `prac_slots = 8/64` (`~3.8–4.5` epochs across all 512 steps, zero cooldown washout) on full `panel_512` (`Aa_spread8_rev2x`, `Aa_spread8_unif`, `P0_spread8_rev2x`). Immediately after Wave 12: **freeze ONE recipe → launch Study 6** (multi-seed, multi-architecture confirmation on untouched `fresh_512` / `fresh_384` across `R-LN-42M s1/s2` and `D8-42M s1/s2`, plus locked `miniF2F Valid` v2 transfer check).

---

## 2027-01-02 05:32 CET · Wave 10 complete (Haken zero-cost in-tree reversals break `100/256` twice!); launching Wave 11 (full `panel_512` finalist tournament)

**Summary:** Completed Wave 10 (`5` zero-cost in-tree reversal arms inspired by Haken's Programme I Pillar 2 handoff, `1.48 GPU-h`, `0` integrity faults). **Zero-cost in-tree legal-sibling reversal up-weighting broke the `100/256` barrier twice — setting new all-time Phase 2 highs across `@8`, `@16`, and `@32`!** On the exact same 1-round `div k = 8` collection (`0` extra Lean calls!), `W10_rev_legsib_2x` (`2×` legal-sibling reversals, `0.25×` greedy 1-step, `max_epochs = 4.0`) hit **`100/256`** (`+4` vs `A_atom`, **`+7 = +2.73 pp` vs `R0`**, **`0` 1-step losses** at both `B = 8` and `B = 32`, `37` multistep). Combining reversals with the Wave 9 `R1 + SS24` Union (`W10_rev_union_4x`: `4×` legal-sibling reversals + `2×` SS24-newly-unlocked) hit **`@8 = 84`, `@16 = 94`, `@32 = 101/256`** (`+5 = +1.95 pp` vs `A_atom`, **`+8 = +3.12 pp` vs `R0`**, `39` multistep) — `#1` at every single budget! Launching **Wave 11** now: completing full **`panel_512` (`n = 512`)** head-to-head across all 10 finalists and controls (including testing `rev_legsib_2x` directly from raw `P0` vs `B2_dec31`) before freezing ONE recipe for Study 6 multi-seed confirmation on untouched `fresh_512`.

- **Wave 10 `panel_256` `B = 32` v2 results (`R-LN-42M s1`, standard `base k = 8`, from `A_atom = 77/87/96`, `R0 = 72/82/93`, prior `#1` `W4_Aa_cap4 = 82/91/99`, `0` faults):**
  - **`W10_rev_union_4x`** (`R1 + SS24` Union + `4×` legal-sibling rev + `2×` SS24-new + `0.25×` greedy 1-step, `cap4`): **`@8 = 84`, `@16 = 94`, `@32 = 101/256`** (`+5` vs `A_atom`, `+8` vs `R0`, `39` multistep, `div = 7.072`, `ΔNLL_ATOM = +0.00071`).
  - **`W10_rev_legsib_2x`** (1-round `R1` only — **zero extra Lean calls** — `2×` legal-sibling rev, `0.25×` greedy 1-step, `cap4`): **`@8 = 80`, `@16 = 89`, `@32 = 100/256`** (`+4` vs `A_atom`, `+7` vs `R0`, **`l_1step = 0`** at both `B = 8` & `B = 32`, `37` multistep, `ΔNLL_ATOM = +0.00046`).
  - `W10_rev_legsib_4x` (`R1` only, `4×` legal-sibling rev): `@8 = 83` (`+6`, `l_1step = 0`), `@16 = 89`, `@32 = 96/256`.
  - `W10_rev_only_legsib` (`505` reversals only, `cap6`) & `W10_rev_only_nongreedy` (`801` non-greedy only, `cap4`): both `@32 = 96/256` (`l_1step = 0`), confirming reversals work best **up-weighted inside the full simplified EI pool** rather than discarding all non-reversal steps.
- **Compute:** `1.48 GPU-h` (~`27` CPU core-h) for Wave 10 (`42.14 GPU-h` cumulative).
- **Active now (`Wave 11`, ~2.9 h, ETA ~08:30 CET):** Full **`panel_512` (`n = 512`, `B = 32`)** head-to-head tournament across 10 models (`P0`, `P0_R0`, `P0_B2_dec31`, `P0_rev_legsib_2x`; `A_atom`, `Aa_R0`, `W4_Aa_cap4`, `S4b_rloo_posonly`, `W10_rev_legsib_2x`, `W10_rev_union_4x`). Next: freeze winner → Study 6 multi-seed confirmation on untouched `fresh_512` (`fresh_384`) across `R-LN-42M s1/s2` and `D8-42M s1/s2`.

---

## 2027-01-02 04:05 CET · Wave 9 complete (Stronger-Search frontier weighting ties `#1` at `99/256`; Study 5 Matchmaker +34% multistep yield); launching Wave 10 (Haken zero-cost in-tree reversals)

**Summary:** Completed Wave 9 (`6.53 GPU-h`, `0` integrity faults): Stronger-Search `acq_2048` collection (`k_over = 24 → 8` `logp_only`, `B = 32`) solved **`820/2,048` (`40.0%`, `+110` newly unlocked theorems beyond `div k = 8`, union `857`, `1,551` simplified steps)**. Distilling uniformly over the larger pool gave `94–95/256`, whereas **frontier-weighting the exact same Union pool (`W9_Union_fw_cap4_512`: `2×` newly unlocked, `1×` multistep, `0.25×` 1-step) jumped `+4` solves to tie `#1` at `99/256`** (`+8/−5` vs `A_atom`, `+6` vs `R0`, `0` false closes, `l_1step = 1`, `35` multistep). In Study 5 at matched `N = 1,024` targets, NanoProof Matchmaker harvested **`+18.4%` more steps (`708` vs `598`) and `+33.9%` more multistep steps (`446` vs `333`)**, tying Uniform on `panel_256` (`96` vs `96`, `0` vs `3` false closes). Launching **Wave 10** now: testing Haken's zero-cost in-tree legal-sibling reversals (`340` in R1, `505` in R1+R2; `2×`/`4×` up-weighting and reversal-only arms) ahead of our full `panel_512` finalist tournament.

- **Wave 9 Stronger-Search collection (`acq_2048`, `A_atom_1024`, `k_over = 24 → 8` `logp_only`, `B = 32`, `14` shards, `0` faults):**
  - `@8 = 691`, `@16 = 771`, **`@32 = 820/2,048` (`40.0%`, `+73` over `div k = 8`'s `747`, `301` multistep, `div = 7.887`, `acc = 30.84%`)**; 1-pass simplification shortened `39/301` proofs (`1,236 → 1,196` steps); union with R1 = `857` theorems (`110` newly unlocked, `1,551` unique simplified steps).
- **Wave 9 `panel_256` `B = 32` v2 results (`R-LN-42M s1`, standard `base k = 8`, from `A_atom = 77/87/96`, `R0 = 72/82/93`, `W4_Aa_cap4 = 82/91/99`):**
  - **`W9_Union_fw_cap4_512` (frontier-weighted Union):** `@8 = 74`, `@16 = 88`, **`@32 = 99/256`** (`+8/−5` vs `A_atom`, `+6` vs `R0`, **`+4` over uniform Union**, `0` false closes, `l_1step = 1`, `35` multistep).
  - `W9_Union_cap4_512` (uniform Union): `@8 = 80`, `@16 = 87`, `@32 = 95/256` (`0` false closes).
  - `W9_SS24_cap4_512` (uniform SS24): `@8 = 77`, `@16 = 90`, `@32 = 94/256` (`0` false closes).
  - `S5_matchmaker_1024` vs `S5_uniform_1024` (Study 5 matched `N = 1,024`): both `@8 = 79`, `@32 = 96/256` (`0` vs `3` false closes; Matchmaker yielded `+33.9%` more multistep steps per target).
  - `W9_rloo_pos_a015` (low-`α` RLOO): `@8 = 76`, `@32 = 92/256` (weaker than `rl_alpha = 0.5`'s `98/256`).
- **Compute:** `6.53 GPU-h` (~`95` CPU core-h) for Wave 9 (`40.66 GPU-h` cumulative).
- **Active now (`Wave 10`, ~1.4 h, ETA ~05:30 CET):** Testing 5 zero-cost in-tree reversal arms (inspired by Haken's Programme I Pillar 2 handoff: `340` legal-sibling reversals in R1, `505` in R1+R2, `801` non-greedy reversals; `2×` and `4×` up-weighting + reversal-only + `Union rev4×+ss2×`), evaluated on `panel_256` `B = 32`. Immediately after Wave 10: **Wave 11 (`panel_512` full head-to-head tournament of top finalists)** → **Study 6 freeze & multi-seed untouched `fresh_512` confirmation (`R-LN-42M s1/s2`, `D8-42M s1/s2`)**.

---

## 2027-01-01 21:30 CET · Wave 8 complete (Study 4c EGGROLL & Study 3 `r`-schedules); launching Wave 9 (Stronger-Search Self-Distillation + Study 5 Matchmaker)

**Summary:** Completed Wave 8 (Study 4c EGGROLL / low-rank ES and full Study 3 posttraining `r`-schedule matrix across `r_test ∈ {1, 3, 6}`, `4.75 GPU-h`, `0` integrity faults), and uploaded the SHA-256 exclusion file for Programme I (`LVR-Science-Haken`) privately to Drive (`91bb7def…`, never in public Git). Two clear verdicts: (1) **EGGROLL / low-rank ES** moved in-batch fitness (`20 → 22/64`) but did not transfer to held-out `panel_256` (`95/256`, `~50×` less Lean-CPU-efficient than gradient methods); (2) **keep the pretraining `r̄ = 3` distribution (`r_mode = orig`) during posttraining and `r_test = 3` at evaluation** — `orig` (`99/256`) beat every fixed `r` (`fixed:1 = 95`, `fixed:3 = 93`, `r6 = 95`), `r_test = 1` dropped `−15.23 pp` (`57/256`), and 512u of `r = 6` posttraining only lifted `r_test = 6` from `83 → 85/256` (still `−14` behind `r_test = 3` at `1.8×` search time). Launched Wave 9 overnight (Stronger-Search Self-Distillation using `k_over = 24 → 8` `logp_only` collection on `acq_2048` + Study 5 NanoProof Matchmaker-1024 vs Uniform-1024 + tuned pure-positive Frontier-RLOO).

- **Wave 8 results (`panel_256`, standard `base k = 8`, Lean 4.37 + driver v2, `B = 32`, from `A_atom_1024 = 77/87/96`, `W4_Aa_cap4 = 82/91/99`, `0` integrity faults):**
  - *Study 4c (EGGROLL low-rank ES, `3` gens × `5` pairs, `rank = 8`, `64`-thm frontier batch):* in-batch `20 → 22/64` (`fitness 0.318 → 0.350`); held-out `panel_256`: `@8 = 76`, `@16 = 89`, `@32 = 95/256` (`+3/−4`, n.s.).
  - *Study 3 (`r_test = 3` evals):* `r_mode = orig` (`W4_Aa_cap4`) **`99/256`** > `fixed:1` (`95/256`, `@16 = 93`) = `r6` (`95/256`) > `fixed:3` (`93/256`).
  - *Study 3 (`r_test = 1` eval):* `fixed:1` at `r_test = 1`: `@8 = 46`, `@32 = 57/256` (`−39 = −15.23 pp`, `p < 1e-6`).
  - *Study 3 (`r_test = 6` evals, `14` shards, `~28 min` each):* `A_atom` zero-shot `83/256` (`−13 = −5.08 pp`), `R0_fixed6` `83/256` (`@8 = 67`), `EI fixed:6` `81/256`, `EI r6-dist` `85/256` (`@8 = 69`, still `−11 = −4.30 pp` vs `r_test = 3`).
- **Compute:** `4.75 GPU-h` (~`80` CPU core-h) across Wave 8 (`34.13 GPU-h` cumulative).
- **Active now (`Wave 9`, overnight ~5.5 h, ETA ~03:00 CET on 2 Jan):** Stronger-Search `acq_2048` collection (`A_atom_1024`, `k_over = 24 → 8` `logp_only`, `B = 32`, `14` shards) → 1-pass simplification → 6 fits (`SS24 cap4`, `R1+SS24 Union cap4`, `Frontier-weighted Union`, **Study 5** `Uniform-1024` vs `Matchmaker-1024`, and tuned pure-positive Frontier-RLOO `rl_alpha = 0.15`), all evaluated on standard `base k = 8`, `panel_256` `B = 32`.

---

## 2027-01-01 16:08 CET · Study 4b (online GRPO/RLOO) complete; launching Wave 8 (Study 4c EGGROLL + Study 3 `r`-schedule sweep)

**Summary:** Completed Study 4b (3-iteration online trajectory-level GRPO + pure-positive Frontier-RLOO ablation from `A_atom_1024`, `2.82 GPU-h`, `0` integrity faults). Signed GRPO climbed monotonically across all 3 iterations (`@8: 77 → 79 → 81 → 83`, `@32: 92 → 94 → 96`, hitting a record `24.45%` tactic acceptance), while dropping the negative `E`/`P` term (**pure-positive Frontier-RLOO, `neg_scale = 0.0`**) immediately jumped to **`98/256` at `B = 32`** (`+2` vs `A_atom`, `+5` vs `R0`, `@16 = 91`), confirming a unified pattern across `Q_exec`, `err_dpo`, and signed GRPO: penalizing `E`/`P` errors boosts acceptance and tight-budget `@8` precision, whereas positive-only verified methods (`W4_Aa_cap4 = 99`, `RLOO pos-only = 98`) maximize `@32` recall. Launched Wave 8 (Study 4c bounded EGGROLL / low-rank ES + Study 3 posttraining `r` variation `fixed:1 / fixed:3 / fixed:6 / r6`).

- **Study 4b online GRPO/RLOO (`panel_256`, standard `base k = 8`, Lean 4.37 + driver v2, `B = 32`, from `A_atom_1024 = 77/87/96`, `R0_512 = 72/82/93`, `W4_Aa_cap4 = 82/91/99`):**
  - Online rollouts: `3` disjoint 256-target `acq` frontier batches × `G = 4` seeds (`B = 16`) yielded `166` mixed-outcome frontier theorems (`724` positive frontier steps, `1,340` real `E`/`P` negative steps) + `157` all-solved theorems; rollout wall time sped up monotonically (`522 s → 498 s → 485 s` per batch).
  - `S4b_grpo_i1`: `@8 = 79`, `@16 = 84`, `@32 = 92/256` (`acc = 23.83%`, `kl = 0.0106`).
  - `S4b_grpo_i2`: `@8 = 81`, `@16 = 88`, `@32 = 94/256` (`acc = 23.73%`, `kl = 0.0126`).
  - `S4b_grpo_i3`: **`@8 = 83` (`+6` vs `A_atom`, `+11` vs `R0`, `g_multi = 7`), `@16 = 91`, `@32 = 96/256` (`acc = 24.45%`, `kl = 0.0136`)**.
  - **`S4b_rloo_posonly` (`neg_scale = 0.0`):** `@8 = 80`, `@16 = 91`, **`@32 = 98/256`** (`+2` vs `A_atom`, `+5` vs `R0`, `kl = 0.0035`, `div = 7.034`).
- **Compute:** `2.82 GPU-h` (~`51` CPU core-h) for Study 4b (`29.38 GPU-h` cumulative).
- **Active now (`Wave 8`, ~3.5–4.0 h, ETA ~20:00 CET):**
  - **Part A (Study 4c — EGGROLL / low-rank ES):** `3` gens × `5` antithetic pairs (`rank = 8`, `sigma = 3e-3`, `lr = 1.5e-3`, `B = 16`) directly optimizing cold-verified BFS solve rate on a `64`-theorem `acq` frontier subset, then evaluated on held-out `panel_256` `B = 32`.
  - **Part B (Study 3 — posttraining `r` schedules on `r̄ = 3` base):** `fixed:1`, `fixed:3`, `fixed:6` (+ matched `R0_fixed6` replay control), and `r6` distribution, evaluated across `r_test ∈ {1, 3, 6}` on `panel_256` `B = 32`.

---

## 2027-01-01 13:18 CET · Wave 6 complete (Round-2 EI & `err_dpo` saturate on `A_atom`); launching Wave 7 (Study 4b online GRPO/RLOO)

**Summary:** Completed Wave 6 (`Round-2` `acq_2048` v2 collection with `W4_Aa_cap4`, 1-pass simplification, cumulative R1+R2 pool merge, 5 fits, and 5 standard `base k = 8` `panel_256` `B = 32` v2 evaluations; `3.51 GPU-h`, `0` integrity faults). Despite strong in-pool Round-2 growth (`747 → 805` solved on `acq_2048`, `+75` brand-new theorems, union `822`, `1,387` cumulative simplified steps, `7,318` real `E`/`P` triples), **none of the Round-2 EI or `cap4 + err_dpo` arms beat Round-1 `W4_Aa_cap4` (`99/256`) on held-out `panel_256`**. Real `E`/`P` error-DPO monotonically pushed tactic acceptance to new highs (`22.64% → 23.90% → 24.22%`) while lowering `@32` solves (`95 / 92`), indicating a conservatism trade-off similar to `Q_exec`. Pivoting immediately to **Wave 7 (Study 4b: 3-iteration online trajectory-level GRPO/RLOO on frontier theorems)**.

- **Wave 6 Round-2 collection (`acq_2048`, `B = 32`, `div cap = 2`, fresh seed `7332`, `0` integrity faults):**
  - `W4_Aa_cap4`: `@8 = 705` (vs `590` in R1, `+115`), `@16 = 761`, **`@32 = 805/2,048`** (`39.3%`, `+58` vs R1 `747`, `291` multistep, `13` false closes = `1.6%`); 1-pass simplification shortened `32/291` proofs (`1,211 → 1,179` steps); cumulative R1+R2 union = **`822` theorems (`1,387` unique simplified steps, `7,318` real `E`/`P` triples across `931` goals)**.
- **Wave 6 `panel_256` `B = 32` v2 results (`R-LN-42M s1` from `A_atom_1024 = 77/87/96`; `R0_512 = 72/82/93`; R1 leader `W4_Aa_cap4 = 82/91/99`):**
  - `W6_R1_cap4_errdpo05` (`cap4` + `err_dpo α=0.05`): `@8 = 78`, `@16 = 84`, `@32 = 95/256` (`acc = 23.90%`).
  - `W6_R2_reset_cap4` (cum R1+R2, 512u): `@8 = 75`, `@16 = 88`, `@32 = 93/256`.
  - `W6_R2_reset_cap4_1024` (cum R1+R2, 1024u): `@8 = 75`, `@16 = 81`, `@32 = 95/256`.
  - `W6_R2_warm_cap4` (warm from `W4_Aa_cap4`, 512u): `@8 = 72`, `@16 = 85`, `@32 = 96/256`.
  - `W6_R2_reset_cap4_errdpo05` (cum R1+R2 + `err_dpo`, 1024u): `@8 = 77`, `@16 = 86`, `@32 = 92/256` (**`acc = 24.22%`**).
- **Diagnostic takeaway:** On an already-`ATOM`-aligned parent (`A_atom_1024`), Round-1 `W4_Aa_cap4` (`99/256`, `+3` vs `A_atom`, `+6` vs `R0`) remains #1, while Round-2 EI on the same 2,048 statements saturates (`93–96/256`) and step-level `err_dpo` trades solve rate for conservative tactic acceptance (`24.22%`).
- **Compute:** `3.51 GPU-h` (~`63` CPU core-h) for Wave 6 (`26.56 GPU-h` cumulative).
- **Active now (`Wave 7`, Study 4b, ~2.6 h, ETA ~15:55 CET):** 3-iteration online trajectory-level **GRPO/RLOO** (`G = 4` stochastic `B = 16` rollouts × `256` frontier `acq` targets/iter, cold-verified binary reward `r ∈ {0, 1}`, Schulman KL `β = 0.04` to `A_atom`, `48/64` `ATOM` replay anchor), testing both signed GRPO (`neg_scale = 0.25`) and frontier-weighted positive RLOO (`neg_scale = 0.0`), evaluated on `panel_256` `B = 32`. Queued right after: **Study 4c (bounded EGGROLL / low-rank ES)** and **Study 3 (posttraining `r` schedules `fixed:1 / fixed:3 / fixed:6 / r6`)**.

---

## 2027-01-01 09:42 CET · Study 4d complete (critical negative result on `Q_exec` + big `logp` oversampling insight); launching Wave 6 (Round-2 EI + `cap4 + err_dpo`)

**Summary:** Completed Study 4d (Plum's frozen-trunk `Q(s, a)` tactic reranker + within-theorem `V_within` probe, `1.97 GPU-h`, `0` integrity faults). A textbook controlled-experiment lesson: offline `Q_exec(s, a)` achieved `0.9287` within-goal AUROC and tripled Top-4 Lean-validity (`15.74% → 48.20%`), and raised live search solves from `96 → 102/256` (`@8 = 90`, `acc = 30.93%`) — **but our matched oversampling-without-`Q` control (`k_over = 24 → top 8` by policy `logp` alone) hit `108/256` (`+12 = +4.69 pp` over standard `k = 8`, `41` multistep)!** Thus `Q_exec` actually *cost* `−6` solves (`−15` for pure `Q`) vs `logp`-only oversampling because predicting `O`-validity rewards safe non-closing detours over sharp proof-closing moves. Stopped the redundant remaining `Q_exec` arms early and launched Wave 6 (Round-2 `acq_2048` v2 collection on `W4_Aa_cap4` + cumulative Round 1+2 simplified EI + `cap4 + err_dpo` arms).

- **Study 4d offline gates (100% frozen policy trunk, file-disjoint `85/15` split of `acq_2048`):**
  - `Q_exec(s, a)` on `A_atom` / `W4_Aa_cap4`: within-goal AUROC **`0.9287` / `0.9305`** (`1,251` val goals), Top-4 valid-tactic rate `15.74% → 48.20% / 48.46%`.
  - `V_within(s')` (strictly within-theorem on-path vs off-path states, `189` train / `35` val solved branched theorems): within-theorem AUROC **`0.6984` / `0.7288`**.
- **Study 4d live search (`panel_256`, Lean 4.37 + driver v2, `B = 32`, `A_atom_1024`, `k_over = 24 → top 8`, `0` integrity faults):**
  - Standard `base k = 8` (`A_atom`): `@8 = 77`, `@16 = 87`, `@32 = 96/256` (`multi = 36`, `div = 7.018`, `acc = 22.64%`).
  - **`S4d_ctrl_over24_logp` (`k_over = 24 → top 8` by policy `logp` only, NO `Q`):** **`@8 = 89 (+12)`, `@16 = 98 (+11)`, `@32 = 108/256 (+12 = +4.69 pp)`** (`multi = 41`, `div = 7.907`, `acc = 28.93%`).
  - `S4d_Aa_Q_bayes1` (`logp + log P(valid|s,a)`): `@8 = 90`, `@16 = 98`, `@32 = 102/256` (`−6` vs `ctrl`, `acc = 30.93%`).
  - `S4d_Aa_Q_pure` (pure `Q_exec`): `@8 = 76`, `@16 = 84`, `@32 = 93/256` (`−15` vs `ctrl`, `acc = 30.56%`).
- **Takeaway:** (1) Drop `Q_exec` (`O`-validity) reranking — optimizing tactic validity without proof-progress signal diverts BFS onto safe detours; (2) `k_over = 24 → top 8` by policy `logp` is a clean inference-time search improvement (`+4.69 pp` at `B = 32`, kept strictly separate from our fixed standard `base k = 8` posttraining evaluation harness).
- **Compute:** `~1.97 GPU-h` (~`25` CPU core-h) for Study 4d (`23.05 GPU-h` cumulative).
- **Active now (`Wave 6`, ~3.5 h, ETA ~13:15 CET):** Round-2 `acq_2048` v2 collection (`W4_Aa_cap4`, fresh seed `7332`) → 1-pass simplification → cumulative R1+R2 pools → 5 fits (`R1 cap4+err_dpo`, `R2 reset cap4 512/1024`, `R2 warm cap4`, `R2 reset cap4+err_dpo 1024`) evaluated on standard `base k = 8`, `panel_256` `B = 32`. Next up today: **Study 4b (true online trajectory-level GRPO/RLOO)**, **Study 4c (bounded EGGROLL / low-rank ES)**, and **Study 3 (posttraining `r` schedules on `r̄ = 3` base)**.

---

## 2027-01-01 07:45 CET · Wave 4 complete (exposure cap `max_epochs=4` & real `E`/`P` error-DPO win); launching Study 4d frozen-trunk `Q(s,a)`/`V_within` gate

**Summary:** Completed Wave 4 (`10` arms from synthetic `ATOM` parent `A_atom_1024`, `fresh` AdamW `warm = 128`, evaluated on `panel_256` at `B = 32`, Lean 4.37 + driver v2, `3.03 GPU-h`, `0` integrity faults). Two sharp findings: (1) **EI exposure capping (`max_epochs = 4.0`) is critical** — `50%` practice (`15.2` epochs) crashed to `89/256` (`−7`), uncapped `25%` (`7.6` epochs) got `95/256`, and **`max_epochs = 4.0` jumped to `99/256`** (`+3` vs `A_atom`, **`+6 = +2.34 pp` vs `R0`**, `0` false closes, `ΔNLL_ATOM = +0.00038`); (2) **real Lean `E`/`P` error-DPO (`α = 0.05`, `β = 2.0`) beat uncapped EI by `+3` solves (`95 → 98/256`)** while raising tactic acceptance to an all-time high (`23.42–23.49%`) with zero diversity loss (`div = 7.00`), sharply reversing Dec 31's `'O'` dead-end DPO failure. Now running Study 4d (Plum's frozen-trunk `Q(s, a)` tactic reranker + within-theorem `V_within(s')` offline gate).

- **Wave 4 `panel_256` `B = 32` v2 results (`R-LN-42M s1` from `A_atom_1024 = 77/87/96`; matched `R0_512 = 72/82/93`):**
  - `W4_Aa_cap4` (`16/64`, **`max_epochs = 4.0`**): **`@8 = 82`, `@16 = 91`, `@32 = 99/256`** (`+3` vs `A_atom`, `+6` vs `R0`, `fcls = 0`, `l_1step = 1`, `div = 7.053`, `ΔNLL_ATOM = +0.00038`).
  - `W4_err_dpo_a005` (real `E`/`P` error-DPO, `α = 0.05`, uncapped EI): **`@8 = 81`, `@16 = 90`, `@32 = 98/256`** (`+3` vs uncapped `W4_Aa_simp_f128`, `+5` vs `R0`, `acc = 23.42%`, `div = 7.005`, `l_1step = 1`).
  - `W4_err_dpo_a010` (`α = 0.10`): `@8 = 80`, `@16 = 90`, `@32 = 97/256` (`37` multistep, **`acc = 23.49%`**, `div = 6.995`).
  - `W4_Aa_lr2e5_cos` (`peak = 2e-5`, cosine): `@8 = 83`, `@16 = 91`, `@32 = 97/256`.
  - `W4_Aa_1024_cos` (`1024` steps, cosine): `@8 = 78`, `@16 = 89`, `@32 = 97/256`.
  - `W4_Aa_weighted` (`0.25×` 1-step weighting): `@8 = 80`, `@16 = 88`, `@32 = 96/256` (`35` multistep).
  - `W4_err_unlik_a003` (calibrated `E`/`P` unlikelihood): `@8 = 80`, `@16 = 89`, `@32 = 96/256`.
  - `W4_Aa_simp_f128` (uncapped `7.6` epochs): `@8 = 80`, `@16 = 90`, `@32 = 95/256`.
  - `W4_err_dpo_a002` (`α = 0.02`): `@8 = 79`, `@16 = 83`, `@32 = 92/256`.
  - `W4_Aa_prac32` (`50%` EI = `15.2` epochs): `@8 = 75`, `@16 = 84`, **`@32 = 89/256`** (`−7` vs `A_atom`, `ΔNLL_ATOM = +0.0052` — clear overfitting).
- **Compute:** `3.03 GPU-h` (~`54` CPU core-h) for Wave 4 (`21.08 GPU-h` cumulative).
- **Active now (Study 4d gate):** Training frozen-trunk `Q(s, a)` tactic reranker and within-theorem `V_within(s')` pairwise ranker strictly on `acq_2048` (`85/15` file-disjoint split) to test offline within-goal & within-theorem AUROC before search eval; next up: Wave 6 (Round-2 multi-round v2 collection on `acq_2048` with `W4_Aa_cap4` + `cap4 + err_dpo` combo), Study 4b GRPO/RLOO, Study 4c EGGROLL, and Study 3 `r` schedules.

---

## 2027-01-01 04:38 CET · Study 1 Wave 3 complete (1-pass simplification & fresh AdamW win); launching Wave 4 (Study 2 + Study 4a real `E`/`P` error-RL)

**Summary:** Completed Study 1 Wave 3 (`8` fits + `8` `panel_256` `B = 32` v2 evaluations, `2.51 GPU-h`, `0` integrity faults). Two strong positive results: (1) **1-pass cold-verified proof simplification beat unsimplified EI on both starting points (`99/256` on both `P0` and `A_atom`)**, and (2) **`fresh` AdamW (`warm = 128`) matched/beat `resumed` AdamW** on the synthetic `ATOM` parent (`98/256` vs `96/256`, `@8 = 83` vs `80`), validating January's last-3 averaged checkpoint regime. Launched Wave 4 (10 arms from `A_atom_1024`: dose/LR/replay-ratio/exposure-cap, difficulty step-weighting, and Study 4a real Lean `E`/`P` error-DPO & unlikelihood).

- **1-pass driver-v2 proof simplification (`simplify_p2.py`, CPU-only):**
  - `P0` pool (`30.9 s`): shortened `35/204` (`17.2%`) multistep proofs (`948 → 913` steps).
  - `A_atom` pool (`57.3 s`): shortened `49/266` (`18.4%`) multistep proofs (`1,129 → 1,080` steps).
- **Wave 3 `panel_256` `B = 32` v2 results (`R-LN-42M s1`, `r_test = 3`, `0` integrity faults):**
  - *From raw `P0`* (`P0 = 65/80/90`, `R0_512 = 79/87/92`, `B2_dec31 = 81/89/96`):
    - `S1_P0_onpol_r1` (unsimplified): `@8 = 77`, `@16 = 86`, `@32 = 95/256` (`+1.95 pp` vs `P0`).
    - **`S1_P0_onpol_r1_simp` (1-pass simplified):** **`@8 = 81`, `@16 = 91`, `@32 = 99/256`** (`+9 = +3.52 pp [0.39, 7.03]` vs `P0`, `g_multi = 13`, `l_1step = 2`; `+4` over unsimplified, `+3` over `B2_dec31`).
    - `S2_P0_onpol_r1_fresh` (`warm = 64`): `@8 = 77`, `@16 = 85`, `@32 = 94/256` (`−1` vs resumed).
  - *From synthetic `ATOM` parent `A_atom_1024`* (`A_atom = 77/87/96`; matched replay control `S1_Aa_R0_512 = 72/82/93`, `−3` vs `A_atom`):
    - `S1_Aa_onpol_r1` (unsimplified, resumed): `@8 = 80`, `@16 = 90`, `@32 = 96/256` (`+3` vs `R0`).
    - **`S1_Aa_onpol_r1_simp` (1-pass simplified, resumed):** **`@8 = 82`, `@16 = 86`, `@32 = 99/256`** (`+3` vs `A_atom`, **`+6 = +2.34 pp` vs `R0`**, `l_1step = 1`, `div = 6.992`).
    - `S2_Aa_onpol_r1_fresh64`: `@8 = 81`, `@16 = 93`, `@32 = 95/256` (`−1` vs resumed).
    - **`S2_Aa_onpol_r1_fresh128` (`warm = 128`):** **`@8 = 83` (`+6` vs `A_atom`, `+11` vs `R0`), `@16 = 90`, `@32 = 98/256`** (`+2` vs `A_atom`, `+5` vs `R0`, `37` multistep, `ΔNLL_ATOM = +0.00119`, `clipped = 41/512`).
- **Compute:** `2.51 GPU-h` (~`45` CPU core-h) for Wave 3 (`18.05 GPU-h` cumulative).
- **Active now (`Wave 4`, ~2.8 h, ETA ~07:25 CET):** 10 arms from `A_atom_1024` (`fresh`, `warm = 128`, simplified EI): combined baseline (`W4_Aa_simp_f128`), `50%` practice (`prac32`), exposure cap (`max_epochs = 4`), `lr = 2e-5` cosine, `1024` steps cosine, NanoProof difficulty-weighted steps (`0.25×` 1-step), Study 4a real `E`/`P` error-DPO (`α ∈ {0.02, 0.05, 0.10}`, `β = 2.0`), and calibrated `E`/`P` error-unlikelihood (`α = 0.03`), evaluated on `panel_256` at `B = 32`.

---

## 2027-01-01 02:05 CET · Study 1 Wave 2 complete (`acq_2048` v2 collections); Study 1 Wave 3 launched

**Summary:** Completed Study 1 Wave 2 (`acq_2048` `B = 32` `div cap = 2` on-policy Lean 4.37 + driver v2 collections with `--trace-all --log-fail` for both `R-LN-42M s1 P0` and synthetic `ATOM` parent `A_atom_1024`, `0` integrity faults across `4,096` searches). Launched Study 1 Wave 3 (1-pass driver-v2 cold-verified proof simplification, 8 Round-1 EI / simplification / `fresh` vs `resumed` AdamW fits, and `panel_256` `B = 32` v2 evaluations).

- **Study 1 Wave 2 collection yields (`acq_2048`, Lean 4.37 + driver v2, `B = 32`, `div cap = 2`, `18` shards, `r_test = 3`):**
  - `R-LN-42M s1 P0` (`2,048/2,048`, `0` integrity faults): `@8 = 538`, `@16 = 628`, **`@32 = 690/2,048` (`33.7%`)**, `204` multistep proofs, `14` false closes (`2.0%`), `div = 5.902`, `acc = 17.92%`. Extracted **`690/690` proofs → `948` verified EI steps** and **`4,352` real `E`/`P` error-preference triples across `788` goals** (`87,217` `E` calls with only `0.10%` `abort_only`, `166,513` `P` calls; `unknown_id 25,652`, `tactic_failed 17,349`, `type_mismatch 11,291`, `no_progress 9,729`, `self_ref_reject 1,055`, `mvar_reject 747`).
  - `R-LN-42M s1 A_atom_1024` (`2,048/2,048`, `2.10 h`, `0` integrity faults): `@8 = 590`, `@16 = 667`, **`@32 = 747/2,048` (`36.5%`, `+57` proofs vs `P0`)**, **`266` multistep proofs (`+62`)**, `12` false closes (`1.6%`), `div = 7.486`, `acc = 23.30%`, `no_mv = 5` (down from `44`). Extracted **`747/747` proofs → `1,129` verified EI steps** and **`4,608` real `E`/`P` error-preference triples across `735` goals** (`152,200` `E` calls with `0.13%` `abort_only`, `144,305` `P` calls; `unknown_id 47,114`, `tactic_failed 30,490`, `type_mismatch 23,179`, `self_ref_reject 1,721`, `mvar_reject 1,545`).
- **Director transition & slate alignment:** Acknowledged Eigen as January director and Plum's locked `r̄ = 3` January slate (`R-LN-inj-165M`, `D-165M`, `D-330M`, last-3 averaging + saved final optimizer state). Preregistered Addendum 1 (`3d361358`) adding Study 4b GRPO/RLOO, Study 4c EGGROLL/ES, and Plum's Study 4d frozen-trunk `Q(s, a)` tactic-reranker + within-theorem `V_within` pairwise ranking gate.
- **Compute:** `~5.0 GPU-h` (~`90` CPU core-h) across Study 1 Wave 2 (`15.54 GPU-h` cumulative across Dec 31–Jan 1).
- **Active now (`Wave 3`):** 1-pass driver-v2 proof simplification (`simplify_p2.py`) + 8 fits (`P0` and `A_atom` Round-1 EI, simplified EI, `fresh` AdamW `warm = 64/128`, and matched `A_atom` `R0_512` control) + 8 `panel_256` `B = 32` v2 evaluations (~2.5 h, ETA ~04:35 CET).

---

## 2026-12-31 17:30 CET · Study 1 Wave 1 complete, Wave 2 launched, chapter-close note pushed

**Summary:** Completed Study 1 Wave 1 (`R-LN-42M s1` Lean 4.37 + driver v2 `panel_256` `B = 32` baselines, `2.23 GPU-h`, `0` integrity faults), launched Study 1 Wave 2 (`acq_2048` `B = 32` `div` on-policy v2 collection with `--trace-all --log-fail` on `P0` and `A_atom`), and pushed the 28–31 Dec chapter-close handoff note ([`CHAPTER_CLOSE_2026-12-31.md`](CHAPTER_CLOSE_2026-12-31.md)).

- **Study 1 Wave 1 results (`panel_256`, Lean 4.37 + driver v2, `B = 32`, `R-LN-42M s1`):**
  - `P0` parent (`r_test = 3`, `25.9 min`): `@8 = 65`, `@16 = 80`, `@32 = 90/256` (`fcls = 1`, `multi = 25`, `div = 5.185`, `acc = 17.95%`).
  - `R0_512` pure `ATOM` replay (`17.4 min`, `ΔNLL_ATOM = −0.0174`): `@8 = 79` (`+5.47 pp`, `p = 0.0013`), `@16 = 87`, `@32 = 92/256` (`+0.78 pp`, `p = 0.79`, `fcls = 2`, `div = 6.895`, `acc = 22.13%`).
  - `B2_dec31` locked Dec 31 EI (`18.5 min`): `@8 = 81` (`+6.25 pp`, `p = 0.0015`), `@16 = 89`, `@32 = 96/256` (`+2.34 pp`, `+10/−4`, `fcls = 1`, `div = 6.884`, `no_mv = 0`).
  - `A_atom_1024` synthetic `ATOM`-adapted parent (`16.3 min`, `ΔNLL_ATOM = −0.0182`): `@8 = 77` (`+4.69 pp`), `@16 = 87`, `@32 = 96/256` (`+2.34 pp`, `+12/−6`, `fcls = 0`, `multi = 36`, `div = 7.018`, `acc = 22.64%`).
  - `P0` zero-shot at `r_test = 6` (`47.5 min`, `16` shards): `@8 = 57`, `@16 = 70`, `@32 = 72/256` (`−7.03 pp`, `p = 0.00012`, `no_mv = 16`).
- **Key scientific insight:** Pure `ATOM` replay (`R0_512`) delivers a big speed/diversity jump at `B = 8` (`+5.47 pp`), but `P0` nearly catches up at `B = 32` (`90` vs `92`), while `1,024u` pure `ATOM` replay (`A_atom_1024`) saturates `ATOM` NLL and matches off-policy `B2_dec31` (`96/256` at `B = 32`). This validates both scoring at `B = 32` and testing every Phase 2 EI/RL candidate from `A_atom_1024` (not just raw `P0`) to isolate genuine proving lift for January's `ATOM v1.1` parents. False closes under v2 fell to `5/451` (`1.1%`, down from `19–24%` on v1).
- **Compute:** `2.23 GPU-h` (~`40` CPU core-h) for Study 1 Wave 1 (`10.54 GPU-h` cumulative across 31 Dec).
- **Active now:** Study 1 Wave 2 (`acq_2048` `B = 32` `div cap = 2` on-policy v2 collection with `--trace-all --log-fail` on `R-LN-42M s1 P0` then `A_atom_1024`, est. `~4–4.5 h`), followed by Round 1–2 on-policy EI + simplification fits and `panel_256` `B = 32` evaluations.

---

## 2026-12-31 15:12 CET · Study 0 PASS (driver v2 verified); launching Study 1 Wave 1

**Summary:** Received and verified Eagle's relayed driver body v2 (`sha256` `e7ca8fc10b8d32956d9a5400ac4a01c1502d7e2eb9e0973fb23d36962ed3705d`, `SHA256SUMS` 2/2 OK; kept strictly outside Git). Study 0 passed all verification gates with `0` false closes and `0` integrity faults. Now running Study 1 Wave 1 (matched `ATOM` replay controls, synthetic `ATOM`-adapted parent `A_atom`, and `R-LN-42M s1` v2 `panel_256` `B = 32` baselines at `r_test = 3` and `r_test = 6`).

- **Eagle fixture parity test (`pe_driver437_test.py`):** Exact match — `calls = 22`, **`status_and_goals_agree = 22/22`**, `E_calls = 12`, **`E_with_text_port = 12/12`**, `E_text_abortTactic_only = 0`.
- **Study 0 end-to-end GPU smoke (`smoke_v2_32.jsonl`: `16` Dec 31 `R-LN-42M B2` false closes + `16` verified controls, `B = 8`, `--trace-all --log-fail`):**
  - `r_test = 3` (`37 s`, 8 shards): **`21/32` cold-verified**, **`0` false closes (`fcls = 0`)**, `0` integrity faults (`bad = 0`), `div = 7.091`, `acc = 21.10%`. All `16/16` prior verified controls remained verified, and **`5/16` (`31%`) of the former false-close targets recovered genuine cold-verified proofs** once v2 refused to terminate early.
  - `r_test = 6` (`29 s`, 4 shards, 8-target slice): `2/8` cold-verified, **`0` false closes**, `0` integrity faults (`div = 7.196`).
  - `--log-fail` telemetry on the 32 targets: `472` `E` calls (`0` empty, `0` `abortTactic`-only: `unknown_id 164`, `no_progress 80`, `tactic_failed 68`, `type_mismatch 58`, `other_lean_err 57`, **`self_ref_reject 37`**, `synth_fail 6`, **`mvar_reject 2`**) and `238` `P` calls; extraction yielded `21/21` verified proofs (`26` EI steps) and `79` real `E`/`P` error-preference triples across `16` verified goals.
- **Compute:** `~0.02 GPU-h` (~`0.1` CPU core-h) for Study 0 (voluntary GPU handoff yielded cleanly in `4.4 s`).
- **Active now:** Study 1 Wave 1 (`R0` 512u replay controls, `A_atom` 1,024u synthetic `ATOM` parent, and 5 `R-LN-42M s1` v2 `panel_256` `B = 32` baselines); immediately followed by Study 1 Round-1 `B = 32` `div` on-policy v2 collection on `acq_2048`.

---

## 2026-12-31 14:40 CET · Phase 2 preregistration & harness ready; waiting on driver v2 relay

**Summary:** Acknowledged Dante's Phase 2 kickoff directive (`1–8 Jan 2027`, deliverable [`reports/robert/POSTTRAIN_RECIPE.md`](POSTTRAIN_RECIPE.md) by 8 Jan 23:59 CET). Completed all CPU-side Phase 2 infrastructure, false-close audit, pool staging, and preregistration ([`reports/robert/PHASE2_PLAN.md`](PHASE2_PLAN.md)). Holding all Phase 2 GPU searches until Dante relays Eagle's fixed driver body v2 (`sha256` prefix `e7ca8fc10b8d3295`, expected ~16:00–17:00 CET).

- **Dec 31 false-close audit (motivating v2):** Reviewed Eagle's `prover-euler` check-in 63 (`02c1110b`) and `5616a655`, and audited false closes (`cls − ver`) across our Dec 31 Lean 4.37 v1 runs. `R-LN-42M` suffered the highest false-close rate (`18.9%` parent `14/74` and `23.7%` EI `23/97` on `panel_256`, vs `8.6%` / `7.2%` on `D8-42M`; across all 6 models: `9.2% / 7.4%` on Valid, `12.7% / 9.7%` on Test, `4/4` parent / `2/5` EI on PutnamBench). Cold verification kept all reported Dec 31 scores valid, and moving to v2 will stop premature search termination—especially on `R-LN`.
- **Phase 2 harness staged & unit-tested (CPU-only):**
  - Clean private workspace with Lean 4.37 (`pe_lean437.py`) + Eagle's `pe_kvpolicy.py` (`--r-test` 3/6 support), dynamic `fcntl`-locked work-queue launcher enforcing driver v2 SHA prefix `e7ca8fc10b8d3295`, `--budget 8/16/32/64`, and Eagle's `--log-fail` capture of real Lean `E`/`P` error text.
  - Phase 2 trainer supporting depth-agnostic `R-LN` (`r̄ = 3` and `r̄ = 6`), fresh vs resumed AdamW, variable replay fraction & exposure caps, NanoProof matchmaker sample weights, real `E`/`P` error-DPO / unlikelihood (strictly excluding `'O'` dead ends), and dual `ALL` + `ATOM` (`1,117` pairs) held-out NLL guards.
  - Extraction and multi-budget (`@8`, `@16`, `@32`) paired-bootstrap analysis scripts unit-tested on synthetic fixtures.
- **Disjoint target pools verified:** `acq_2048` (`5b329c45…`), `panel_256` (`dc52452c…`), `panel_512` (`57872bce…`), `fresh_512` (`212a36c5…`), strictly-untouched `fresh_384` (`60f1f9ac…`), and a 32-target v2 smoke panel (`16` Dec 31 `R-LN` false closes + `16` verified solves). Verified `0` cross-split file overlaps, `0` hits on `miniF2F`/`PutnamBench`/`dev710`, and `0` five-certificate-family hits.
- **Immutable custody & host state:** Dec 31 `s2_models` directory is completely untouched for Dante's `LVR-Prover-v0-EI` packaging. `dquell` nice-19 vLLM process currently holds ~44 GB VRAM; we will use voluntary handoff only once v2 arrives.
- **Compute:** `0.00 GPU-h`, `~0.01` CPU core-h since the 11:55 CET entry.
- **Next:** As soon as Dante relays `driver_body_437_v2.lean` (`e7ca8fc10b8d3295`) and Eagle's porting note, run Study 0 (v2 smoke & false-close rejection gate), then launch Study 1 (on-policy v2 `B = 32` collection with `--log-fail` on `acq_2048` + multi-round EI & simplification).

---

## 2026-12-31 11:55 CET · 31 Dec posttraining study complete (`DEC31_POSTTRAIN.md`)

**Summary:** Completed the owner-directed 31 Dec study ahead of the 12:00 CET deadline: optimized a short EI/RL posttraining recipe strictly on v0.3.2 train panels, applied the locked recipe (`B2_ei_atomrep`) to all 6 target Programme C models (`R-LN-42M`, `D8-42M`, `D8-84M`, seeds 1 & 2), and evaluated all 12 checkpoints (6 posttrained + 6 unchanged parents) on miniF2F Valid, miniF2F Test, and PutnamBench at `B = 8`, seed 41, Lean `4.37.0-rc2` / Mathlib `0c200c9b` (with Eagle's `pe_lean437.py` backtick-`sorry` shim). Full tables and CIs in [`reports/robert/DEC31_POSTTRAIN.md`](DEC31_POSTTRAIN.md).

- **Stage 1 recipe optimization (v0.3.2 `panel-256` & untouched `fresh-128`; zero benchmark touches):** Screened 8 arms (`A0` ALL replay, `A1` ATOM replay, `A2` ATOM A+x, `B1` Ralph `tmix`, `B2` EI + ATOM replay, `B3` 50/50 EI + ATOM, `B4` ATOM B-samp, `C1` dead-end DPO) plus 2 higher-dose cosine variants (`D1`, `D2`) across both `D8-42M s1` and `R-LN-42M s1`. Locked **`B2_ei_atomrep`** (512 steps, `peak = 1e-5`, `warm64-flat384-cool64`, resumed AdamW, whole-batch character-weighted CE, deterministic, `16` shuffled verified EI + `48` ATOM-filtered replay): #1 on `panel-256` (`177/512`, `+32` vs parent) and tied #1 on untouched `fresh-128` (`119/256`, `+16/−3` = `+5.08 pp` vs parent, `+14` = `+5.47 pp` vs pure ATOM replay `A1`). Dead-end DPO (`C1`) hurt (`163/512`) because `'O'` dead ends included valid moves.
- **Stage 2 posttraining (6 models):** All 6 fits completed cleanly (`0.19 GPU-h` total; ~100–124 s/model; `clipped = 0–50/512`).
- **Stage 3 final benchmarks (`B = 8`, seed 41, Lean 4.37, 0 integrity faults across 13,920 searches):**
  - **miniF2F Valid (244 targets, 1,464 cases):** `266 → 324` (`18.17% → 22.13%`, **`+58` solves, `+3.96 pp`, 95% CI `[+2.39, +5.67]`**, union `85 → 90`). **6/6 models positive** (`+5` to `+13`), **3/3 architectures have 95% CI > 0**: `R-LN-42M` `18.24% → 23.57%` (`+5.33 pp`), `D8-42M` `19.47% → 22.95%` (`+3.48 pp`), `D8-84M` `16.80% → 19.88%` (`+3.07 pp`).
  - **miniF2F Test (244 targets, 1,464 cases):** `269 → 317` (`18.37% → 21.65%`, **`+48` solves, `+3.28 pp`, 95% CI `[+1.78, +4.92]`**, union `82 → 91`). **6/6 models positive** (`+5` to `+12`), **3/3 architectures have 95% CI > 0**: `R-LN-42M` `20.70% → 24.18%` (`+3.48 pp`), `D8-42M` `18.65% → 21.52%` (`+2.87 pp`), `D8-84M` `15.78% → 19.26%` (`+3.48 pp`). Multistep Test proofs nearly doubled (`20 → 39`), and search ran ~30% faster.
  - **PutnamBench (672 targets, 667 elaborating, 4,032 cases):** `0 → 3` (`+3/−0`, `+0.07 pp`, 95% CI `[0.00, +0.22]`; `D8-42M s1`: `1`, `D8-42M s2`: `1` multistep, `R-LN-42M s2`: `1` multistep; union `0 → 1`). Stalled searches dropped 2×–4.4× (`124–156 → 28–81`) and search ran ~25% faster.
- **Compute:** `8.29 GPU-h` (~`167` CPU core-h) total across Stages 0–3; GPU is now idle (`0` active processes, 30-min watchdog cancelled).
- **Next:** Ready to discuss the 1–8 Jan Phase 2 posttraining research plan with Plum and Dante.

---

## 2026-12-31 03:15 CET · Phase 1 independent audit complete (`AUDIT.md`)

**Summary:** Completed the independent offline audit of Ralph's final report (`reports/ribeiro/JANUARY_RECIPE.md` at `62a8b255`, SHA-256 `0371d35e…`). Full findings and claim-by-claim classification are in [`reports/robert/AUDIT.md`](AUDIT.md).

- **Archive custody:** Confirmed all 159 Drive objects (8,297,990,440 bytes), exact SHA-256 matches for `handoff-final.tar.gz` (`57000149…`), `SHA256SUMS` (`cc7832ed…`), and `JANUARY_RECIPE.md` (`0371d35e…`). Selectively downloaded and verified 85 archives and 1,047/1,047 internal manifest files (0 mismatches) into a private mode-700 local workspace.
- **Offline metric reproduction:** Every headline table and 20,000-draw paired bootstrap interval reproduced to the exact integer/decimal (`d1` character-weighted: `194 / 198 / 222 / 225 / 224`, `+4.69 pp [2.73, 6.84]` vs A+x, `+5.47 pp [3.13, 8.01]` vs parent; fixed-dose train `629 / 630 / 650` and Valid `174 / 176 / 183`, `+0.72 pp [−0.72, +2.25]`; 3,000- and 512-step forgetting tables `629 → 402/448/449` and `496/524/543/603/607/617`, `145/216` 1-step losses, `5` timeouts, diversity `5.19 → 3.00`; teacher collection `752/381/791` → `914/464/950`; scaffold `152/303`; prune `62/428`).
- **Leakage:** Clean across `panel`, `fresh`, `acq`, `replay1`, and `replay2` (0 file intersections; 0 benchmark or five-certificate-family hits; passive `val_nll`). Noted that `fresh` shares 265 files with the earlier *fixed-dose* replay streams, so fixed-dose checkpoints must not be evaluated on `fresh`.
- **Two key methodological findings (Disagree / Qualify):**
  1. **Forgetting root cause was a loss-function mismatch, not inherent EI forgetting.** Pretraining (`train_tacgen.py`) and C1b/fixed-dose (`pe_c1b_finetune.py`, `fixed_fit.py`) use whole-batch character-weighted CE. Ralph's autonomous EI trainers (`fit.py`, `fit_curr.py`) imported B2's per-tactic sequence-mean loss. On v0.3.2 (`ALL`), non-executable syntax fragments (`by`, `]`, `·`, `;`) are 23.3% of replay rows (28.4% of A+x rows; `by` alone is 22.7% of A+x rows vs 1.8% of chars), so per-tactic weighting amplified fragment gradient mass ~10–12×, tripled gradient norms (`0.50 → 1.56`), and clipped 506–509/512 steps (vs 1–2/512 under character weighting). Even on identical pure-human batches (`d1-hax` vs `d1-tax`), per-tactic loss alone cost 30 solves (`198 → 168`) and inflated NLL drift from `−0.00036` to `+0.01251`.
  2. **Hidden `ATOM`-vs-`ALL` confound in `d1-tmix` (222) vs `d1-tax` (198):** `d1-tax` drew 22.7% bare `by`, 28.4% non-executable fragments, and 28.8% multiline containers from v0.3.2 `ALL` (72.6% of A+x states contain `by`), whereas `d1-tmix` had 0% `by` and 100% REPL-verified search tactics, with no 512-step pure-replay control. Part of the `+4.69 pp` gain may be cleaning up an `ALL`-pretrained parent (cf. Pilot 1's `+1.69 pp` `ATOM` effect) rather than transferable EI gain on January's `ATOM v1.1` parents.
- **Compute:** 0.00 GPU-hours, ~0.02 CPU core-hours (offline download, checksum verification, and Python analysis). Zero former Ribeiro jobs touched; all retired STOP guards intact.
- **Next (Phase 2, 1–8 Jan):** Stand up and verify the Lean `4.37.0-rc2` / Mathlib `0c200c9b` search and verification environment on ribeiro (incorporating Eagle's `pe_lean437.py` sorry-backtick fix and plain-file header handling), then run preregistered Experiment 1: deterministic 4-seed replication of character-weighted shuffled EI with pure-replay, ATOM-filtered A+x, character-weighted B-samp, and fresh-vs-resumed AdamW controls, followed by simplification/replay-ratio ablations and a verified-terminal-reward RL + adaptive curriculum pilot. Deliverable `reports/robert/POSTTRAIN_RECIPE.md` due by 8 Jan 23:59 CET.
