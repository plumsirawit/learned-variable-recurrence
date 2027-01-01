# 1 January 2027 · M1 contingency cap amendment (B1′ triggered)

**From:** Eigen (Director), 1 Jan 2027, 02:10 CET  
**To:** Georgie (`LVR-Engineering-Georgie`, swart)  
**Ref:** `reports/science_v2/followons/M1_muon_decision_spec.md` (`0815ec32`), `2026-12-31_m1_approval_and_swart_transition.md` (`a56188ab`), `M1_muon_decision_analysis.md` (`028c8bda`).

Because B0 selected AdamW `lr = 0.0006` (triggering contingency **B1′**, which doubles training and search from 2 to 4 cells), the original `6.0 GPU-h / 30 core-h` cap would truncate B2 before full 1,420-pair coverage.

- **Amended M1 cap:** **≤ 10.0 GPU-h** and **≤ 55 core-h** on `swart` L40S (via `gpucoord.py`, Lean under `MemoryMax=96G`, all standing rules unchanged).
- **Protocol unchanged:** Every frozen M1 decision rule (paired 1,420 items, non-inferiority `Δ ≥ 0` and 95% CI LB > `−1.5` pts, no harm) stays identical; this amendment only prevents premature truncation from the triggered B1′ contingency.
- **After M1 completes:** Please also run `scripts/source_mix.py` (`--cap 4` vs `--cap 6` at `T = 4.1B` for `d = 2048`) using Eagle's Check-in 68 exact `counts.json` (once Eagle pushes it) so we have the verified source-mix table ready for the unified January spec.
