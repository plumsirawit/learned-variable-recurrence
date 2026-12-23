# Programme D: 5M Lean pilot preregistration (FROZEN 2026-12-23 16:05)

**Authority:** the owner in session, 23 Dec: "lift Programme D limits and run the 5M pilot". This lifts the director's
earlier Programme D limits (4 CPU core-h, 0 GPU) for this pilot.
- Every GPU job goes through gpucoord, with tickets named `pd-*`.
- **Hard stop:** pd-* tickets ≤ **14 GPU-h** (training plus sweep about 4.5, search about 7, plus margin).
- Dev data only. Tests, miniF2F and Track C stay closed.

**Basis:** pilot_prereg_draft.md, sections 1, 3, 4 and 5 unchanged; the hypotheses, endpoints, gates and thresholds
are carried over verbatim. The changes are listed below.

## Changes from the draft (stated before any pilot outcome)

1. **The RLN arm reuses the existing checkpoints `rln_s1_R_ln_lr0.001_s{1,2}`.** They were trained on 21 Dec with
   exactly the frozen recipe (same spec: 30k steps, batch 64, lr 1e-3, warmup 1,000, loop pre 1, core 2, coda 1,
   r̄ 3, LN, compile; seeds 1 and 2).
   - MOM and INJ use `scripts/pd_tacgen.py`, a subclass of the same TacGen. α and γ are created after the shared
     weights, so with the same seed the shared initialisation is bit-identical. CPU check: all shared tensors equal,
     logits equal to RLN at r = 1, 3 and 8 at init.
   - The data order (`random.seed(seed)`) and the depth sequence (`random.Random(seed + 1000)`) are identical.
   - Pairing is therefore exact up to GPU run-to-run nondeterminism and the two days between runs (no trainer change
     touches this path).
   - This saves about 4 GPU-h.
2. **INJ is run** (the recommended third arm, the prior-art control). G-D1 then uses the stricter comparator, as
   the draft states ("or INJ's, if run"): MOM must also beat INJ.
   - INJ is evaluated against RLN with the same rules, as a reported secondary.
3. **Stability stop:** the draft's in-run triggers are checked from the training logs and the final α after
   training, because the trainer has no per-step α hook. An arm violating them is reported as stability-stopped
   and excluded from G-D1.
4. **Search** (secondary, only if G-D1 passes): exactly the B2 evaluation protocol.
   - 710 dev theorems, k 8, 32 expansions, sample seeds 11 and 12, 20 shards, harness v2.
   - The **uncached** decoder, identical for all arms.
   - r = 3 and r = 6 via m4_search `r_test`.

## Implementation and checks

| item | |
|---|---|
| model | `scripts/pd_tacgen.py`. mom: H[t+1] = LN_c(R(H[t]) + α(H[t] − H[t−1])), α₀ = 0, H[−1] = H[0]. inj: H[t+1] = LN_c(R(H[t] + γ⊙H[0])), γ₀ = 0. α and γ have no weight decay (separate AdamW group) |
| CPU checks (passed, 2026-12-23 16:05) | shared init identical to RLN; init logits identical at r = 1, 3, 8; params MOM 5,072,961, INJ 5,073,280 (RLN 5,072,960); gradients reach α and γ; causality leak 0 |
| sweep | `scripts/pd_depth.py`: dev NLL per char at r ∈ {1, 2, 3, 4, 6, 8, 12, 16} on the trainer's 2,000-example dev subsample; r = 16 diagnostics (relative step, turning cosine, pre-LN norm); α and γ |
| primary | mean D(8, 12, 16), D(r) = NLL(r) − NLL(3) |
| guard | NLL(3) of MOM ≤ RLN + 0.005, in both seeds |

**Plan and cost:**

| stage | GPU-h |
|---|---:|
| MOM s1, s2 and INJ s1, s2 trained together in one ticket (C0 R-LN: 7,213 s each with a 0.3 VRAM share) | about 3–4 |
| depth sweep, 6 checkpoints | about 0.3 |
| search, if G-D1: 2 arms (MOM and the better comparator, plus RLN) × 2 seeds × 2 depths × 2 search seeds | about 7–9 |

**Ordering:** queued behind the running B2 tickets (FIFO). B2 keeps running.
