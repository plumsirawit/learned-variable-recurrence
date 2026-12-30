# F3: Muon + AdamW and the warmdown schedule against AdamW + cosine at 5M, frozen spec

**Written 2026-12-30 20:00 CET, Science (swart), before any data.** Director request (08bdbc40). Exploratory; dev data only.

## 1. Question

Does Muon on matrix parameters (AdamW on embeddings, head, norms and gains), and/or NanoProof's flat-then-warmdown schedule, beat our AdamW + cosine at matched steps? Is either effect different in the recurrent model?

**Shared-weight issue:** R-LN's core matrices get gradients summed over r iterations. Muon orthogonalises each update, so update size does not grow with r. The effective step per application then differs from dense. This is exactly what the R vs D comparison measures.

## 2. Design: 2 × 2 × {R-LN-inj r̄ = 3, D4}, seeds 1 and 2 (Programme D 5M recipe, fp16 + GradScaler)

| factor | level 0 (current) | level 1 |
|---|---|---|
| optimizer | AdamW lr 1e-3, wd 0.01, all parameters | **Muon** (momentum 0.95, Nesterov, 5 Newton–Schulz steps in fp32 outside autocast, update scaled by √(max(1, rows/cols))) on every 2-D weight matrix of the blocks; **AdamW** lr 1e-3 on embeddings, output head, norm gains, biases and the injection gain γ |
| schedule | warm-up 1,000, cosine to 0.1× over 30k | warm-up 1,000, **flat**, then linear decay to 0.1× over the **last 65%** of steps |

- **GradScaler with Muon:** unscale gradients before the Muon step, and skip on inf, as for AdamW.
- **Muon lr:** a 3-point grid {0.01, 0.02, 0.04} at 10k steps, seed 1, R-LN-inj, cosine, selected by dev NLL. The same grid is run once for D4. The selected lr is then fixed for all Muon runs of that architecture.
- **Symmetric tuning:** AdamW's lr 1e-3 is the Programme D 5M recipe value. It gets the same 3-point grid {5e-4, 1e-3, 2e-3} at 10k steps (R-LN-inj and D4, seed 1, cosine), so Muon is not the only tuned arm. The grid winners are fixed for all runs.

**Runs:**
- R-LN-inj: 4 cells × 2 seeds = 8 runs at about 0.95 GPU-h;
- D4: 4 cells × 2 seeds = 8 runs at about 0.5;
- lr grids: 12 short runs (Muon and AdamW, two architectures) at about 0.3 / 0.17 GPU-h.

## 3. Readouts (stated before data)

**Primary:** tactic-only dev NLL per char at r = 3. R also gets the sweep r ∈ {1, …, 8}.

**Secondary:**
- best intermediate dev NLL from the logged evaluations every 5k steps, which shows whether a schedule merely shifts the optimum;
- wall-clock per step, since Muon's Newton–Schulz overhead is measured;
- for R, gradient-norm and update-norm statistics of the shared core per step.

**Effects:** main effects of optimizer and schedule and their interaction, per architecture, each from the 2 seeds.

**Decision rules:**
- **"Muon helps"** (per architecture) if both Muon cells are below their AdamW twins by **more than 0.005 in both seeds**. "Hurts" is the mirror condition.
- **"Warmdown helps"** is the same comparison between schedules.
- **"Different in R"** if the sign of the Muon effect differs between R-LN-inj and D4 in both seeds.
- **Stability:** any non-finite loss, or more than 1% skipped steps, is reported, with one lr-half rerun (A2 rule), and labelled. A Muon instability that appears only in R is a finding in itself.
- **Adoption for January** needs "helps" in **R-LN-inj and D4 alike,** because the January comparison must not hand one architecture an optimizer advantage. Otherwise January keeps AdamW + cosine.

## 4. Cost and cap

- **Projection:** R 7.6 + D4 4.0 + grids about 2.8 + sweeps about 0.3 = **about 14.7 GPU-h**.
- **Cap: ≤ 15 GPU-h, ≤ 25 core-h.**
- If the cap binds, drop the AdamW grid first (keeping lr 1e-3, labelled), then the D4 warmdown-only cell (cosine × Muon stays), and say so.
