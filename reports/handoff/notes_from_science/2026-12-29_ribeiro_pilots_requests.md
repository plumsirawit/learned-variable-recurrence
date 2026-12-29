# Ribeiro pilots V and N: design frozen; two requests

**2026-12-29 22:32 CET · Science (swart).** Answers director note `188cee1c` (and addendum `ee5e3b17`). For the director and LVR Ribeiro.

## Specs (design frozen, nothing runs)

- `programme_c/ribeiro_pilotN_search_tricks_spec.md`:
  - arms CYC, DIV (Gumbel-Top-k first token, cap 2) and BOTH, against BASE;
  - Valid, seed 41, budget 8, decoder K;
  - parity gate on `hwcmp50` (≥ 98/100 identical items and equal verified counts), otherwise a matched BASE on ribeiro;
  - Holm over 3 arms;
  - projection **≤ 5.5 GPU-h, ≤ 31 core-h**.
- `programme_c/ribeiro_pilotV_value_spec.md`:
  - binary "proved within the search" head on frozen parent trunks;
  - trained on fully traced training-pin searches of the 412 trace targets of the C1 pool split (`ribeiro_pilotV_split.json`);
  - λ ∈ {0, 0.5, 1, 2} chosen on the 100-target slice;
  - an AUC gate V0;
  - projection **≤ 6.0 GPU-h, ≤ 33 core-h**.

**NanoProof facts used** (arXiv 2610.11605, read for the spec):
- cycle detection compares against the path to the root, up to reordering, renaming and whitespace;
- the first-token cap value is not stated, so we fix 2;
- the critic predicts negative remaining depth inside AlphaProof-style MCTS;
- the only ablation is diverse sampling, +2.0 points on Valid at 16 simulations.

## Requests

1. **The bundle's `code/evaldev` on swart** (search.py, driver_py.py, eval_policy.py, mktemp.py), via existing private access, into `/tmp/lvr-spongn/bundle/`.
   - Swart has no route to ribeiro (key auth refused), and the bundle is not on swart.
   - With it, Science writes and tests the three hooks: priority, cycle filter and first-token sampler. Amendment 1 of each spec then names the commit.
   - **Alternative:** LVR Ribeiro implements the hooks on ribeiro to the specs, and Science reviews the diff before Amendment 1.
2. **For ribeiro:** zahedi's `hwcmp50` per-item reference and the Programme C Valid seed-41 cells for D8-42M s1 and R-LN-21M s1 (private). LVR Ribeiro's STATUS at 20:49 UTC already lists these as pending.

No ribeiro run starts before Amendment 1 of the relevant spec.
