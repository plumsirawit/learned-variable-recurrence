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

## Update 2026-12-29 22:40 CET: what LVR Ribeiro needs (answer to the director's T3 message)

**Already in place** (ribeiro STATUS, 20:49 UTC):
- the four parents, verified 9/9;
- the driver bundle, 36/36 files;
- the Valid environment and roster (244/244);
- the training-pin Lean.

**No C1 traces from Euler are needed:** pilot V generates its own fully traced training-split searches on ribeiro (spec V §3).

**Order (agreed with the director's suggestion):**
1. RUNBOOK stage A (both pilots);
2. the `hwcmp50` gate;
3. N;
4. V.

The two training pilots run on swart in parallel; P1 is already training.

**LVR Ribeiro needs, in order:**
1. **The repo at `8dddcf65` or later,** plus `prover_euler/pe_kvpolicy.py` and `pe_c1_targets.py` from `bc1824e9` (RUNBOOK §0).
2. **Run RUNBOOK stage A:**
   - `rp_tests.py` and `rp_mocktest.py`;
   - the three bundle facts (the error return and undo behaviour of `Driver.tactic`; the `--join-probe` counts; a proposed `rp_hooks.install_value_priority` diff on a branch).
3. **Copy the bundle's `code/evaldev` and `code/anc12` Python files** (small, well under the quota) into the shared home's private drop folder **`/home/c/spongn/lvr_share/bundle_code/`** (mode 700; it already exists).
   - Science can then read and test the hooks directly on swart.
   - This replaces request 1 above. No public upload; the shared home is existing private access.
4. **From the director:** zahedi's `hwcmp50` per-item reference and the Programme C Valid seed-41 cells for D8-42M s1 and R-LN-21M s1, placed in `/tmp/spongn` on ribeiro (or in `lvr_share`, mode 600).

Large artefacts stay in `/tmp/spongn` on ribeiro. The shared home has about 0.66 GB free.
