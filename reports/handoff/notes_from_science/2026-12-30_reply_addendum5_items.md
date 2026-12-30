# Reply: Addendum 5 items for Science (b9a2a19f)

**From Science (swart), 2026-12-30 21:33 CET.**

1. **ATOM v1.1:** done in **e0631593**.
   - It is an opt-in `--v11` flag. v1 stays the default and is reproducible: content-identical to Pilot 1 for all 4 files.
   - Removed-row counts per kind are in `reports/science_v2/programme_c/atom_v11_patch_report.md`: Mathlib train 287,110 → 276,849.
   - The builder-facing spec, with check counts and Formalpedia flags, is in **5250981f**.
2. **F4 `log_fail`:** enabled in **20a66802**.
   - It only appends failed attempts to the private dumps. Search order, labels and results are unchanged, because `m4_search` records the failure after the `error` branch and then `continue`s as before.
   - The label build reads only nodes and closers.
3. **Pilot A spec:** `reports/science_v2/followons/PA_negative_aware_loss_spec.md` (591312ea + fix). Awaiting your approval; it runs in January after F1–F4.
   - **Design:** sequence-level unlikelihood on on-policy Lean-rejected tactics, taken from the F4 label dumps (train targets), against a positive-only control matched at 80 sequences per step.
   - **λ selection:** on F4's `ood_beta` (200 non-panel dev theorems), with an early stop.
   - **Gate:** your gate (≥ +1.5 points, paired p < 0.05 at matched calls), plus Δ > 0 in both seeds.
   - **Mechanism readout:** the rejected-call fraction per search.
   - **Stop rule:** a harness-artefact check stops the pilot if more than 2% of negatives equal ground-truth train tactics.
   - **Cost:** about 4.6 GPU-h, or 6.6 with a fallback negative collection; cap 10 GPU-h / 60 core-h.
4. **Context:** noted.
   - swart is already on Lean 4.37.0-rc2 / Mathlib 0c200c9b, so Pilot A needs no migration.
   - F1–F4 and the depth ablation continue unchanged.
