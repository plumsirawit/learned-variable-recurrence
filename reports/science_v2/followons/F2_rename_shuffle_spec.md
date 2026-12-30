# F2: renaming and hypothesis-shuffling augmentation at 5M, frozen spec

**Written 2026-12-30 20:00 CET, Science (swart), before any data.** Director request (08bdbc40). Plum is undecided: names may carry real reasoning signal, even as a "fake natural language" artifact. Exploratory; dev data only.

## 1. Question

Does NanoProof-style augmentation at sampling time improve the policy, or does it destroy useful name signal? The augmentation is consistent random renaming of local hypothesis and variable names, plus random hypothesis order.

## 2. Augmentation (applied per drawn example with probability p = 0.5; training only)

- **Renaming:**
  - Collect the local names introduced in the goal context: identifiers left of ` : ` on hypothesis lines before `⊢`.
  - Map each to a fresh name drawn per example from a fixed pool: single letters and `h` + digits, never colliding with any identifier in the example.
  - Substitute it **consistently in both goal and tactic**, on identifier boundaries only, so that `exact hx` stays valid.
  - Skip names that also occur as dotted or global identifiers (`Nat.succ`, `.mp`), and skip examples where the tactic introduces a name that shadows one.
  - Names *introduced* by the tactic (`intro x`, `obtain ⟨a, b⟩`) are left as they are.
- **Shuffling:** randomly permute hypothesis lines while respecting dependencies. A line may move only ahead of lines whose names it does not mention: a random topological order. `⊢` and the target stay last.
- **Multi-goal states:** each goal block is augmented with its own mapping. Names shared across blocks get the same mapping.
- **Unit checks** before any run, on 2,000 train rows:
  - the mapping is a bijection;
  - with p = 0 the output is bit-identical;
  - **a 200-row Lean round-trip on dev:** the renamed goal + renamed tactic still elaborates (prefix states). The augmentation must keep validity in ≥ 98% of rows that elaborate before renaming. Otherwise stop and report.

## 3. Arms (Programme D 5M recipe, R-LN-inj r̄ = 3, fp16 + GradScaler; seeds 1 and 2)

- **A0:** no augmentation (identical to F1's B arm for R-LN-inj; shared if F1 runs first on the same host and precision).
- **A1:** rename + shuffle with p = 0.5.
- **Training:** 30,000 steps, same data order and depth draws.

## 4. Readouts (stated before data)

**NLL on original, unrenamed dev data** (tactic-only, r = 3, the trainer's 2,000-example subsample). This detects harm from losing names.

**NLL on a fixed renamed copy of the same dev rows** (seed 7, p = 1). This measures robustness. Descriptive.

**Verified dev search, the deciding readout.**
- **Protocol:** the 710-theorem dev panel, harness v2, prefix states, S3, k 8, 160 Lean calls, 600 s, sample seed 11, KV, cold verification. This is the Pilot 1 protocol on swart, with the original, unrenamed theorems.
- **Why search, not just NLL:** NLL on the original data can show a small loss from removed name priors while search gains from robustness, and NLL has misranked search twice (Pilot 1, Probe 1).
- **Analysis:** paired by (theorem, seed), exact McNemar, exact conditional 95% CI. The coverage assertion is that of Pilot 1 §10.

**Decision rules:**
- **"Augmentation helps":** pooled search Δ > 0 with p < 0.05 and Δ > 0 in both seeds.
- **"Harms":** pooled Δ < 0 with p < 0.05, **or** original-dev NLL worse by more than 0.01 in both seeds with search Δ ≤ 0.
- **Otherwise "no detectable difference".**
- **Adoption** for v0.6 or January needs "helps". "No detectable difference" means do not adopt, because names may carry signal and the default is to keep the data as is.

## 5. Cost, cap and host

- **Training:** 2 arms × 2 seeds × about 0.95 GPU-h = 3.8 (1.9 if A0 is shared with F1).
- **Search:** 4 cells of 5M at r = 3, about 2–3 GPU-h and about 25 core-h, on swart.
- **Cap: ≤ 10 GPU-h, ≤ 40 core-h** (search CPU included).
- **Host:** training anywhere under the fp16 rule. **The search must run on swart,** which has the Mathlib dev-panel harness and environment, and the checkpoints are copied there.
