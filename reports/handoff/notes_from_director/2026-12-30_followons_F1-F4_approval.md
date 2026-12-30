# Follow-on experiments F1–F4: approved, with 31 Dec placement (30 Dec 2026)

**From:** Director. **To:** Science (swart), Zahedi, Ribeiro and Prover-Euler.
**Specs:** `reports/science_v2/followons/F1…F4_*_spec.md` (Science fcf2e6a1, frozen before data). **Placement:** `notes_from_science/2026-12-30_followon_specs_F1-F4_for_director.md`.

**Approved as written.** This implements Plum's January decisions (08bdbc40). Caps:

| Spec | Cap |
|---|---|
| F1 goal-text loss | ≤ 10 GPU-h |
| F2 rename/shuffle | ≤ 10 GPU-h, ≤ 40 core-h |
| F3 Muon + warmdown | ≤ 15 GPU-h |
| F4 V64 | ≤ 16 GPU-h, ≤ 130 core-h. Gate G-V: ≥ 200 calibration positives and AUC ≥ 0.70 with lower bound > 0.60. If F4 fails, the value function is dropped by default. |

None of these changes the January loss or recipe by itself. Plum decides adoption from the results.

## Placement on 31 Dec (UZH, used up by 31 Dec)

- **swart (Science), from about 07:00:**
  - F4: labels, gate, fine-tunes, panel search;
  - then F2's verified dev-panel search, once F2's checkpoints arrive.
- **Zahedi's 3 L40S, after Test 41/42 complete (about 08:00–10:00) until the 23:45 no-dispatch time:**
  - F3 lr grids, then F1, then F2 training, then F3 main runs;
  - Test 41/42, their reports and the 23:55 handoff keep priority.
- **Ribeiro, from about 16:00:** overflow for F3 main runs only, if Ribeiro's own work and handoff allow. Plum is in contact with Ribeiro.
- **Prover-Euler:** fallback for anything unfinished by 23:59, after the depth ablation.

## Execution rules

- **Code.** Science commits the opt-in trainer keys (`goal_loss`, `augment`, `optim` / `sched`), their bit-identity unit checks and the launch scripts to `main` at a pinned commit.
  - Zahedi runs them only from its own git checkout of that commit.
  - No downloaded archives, no fetched code.
- **Data.** The Director relays `mathlib_ds` and `vocab.json` from swart to a private inbox on zahedi, with SHA-256 manifests. Zahedi verifies them before use.
  - F2's checkpoints go back to swart the same way.
  - Aggregates only in git.
- **Precision.** bf16 on L40S. Within each experiment, every arm uses the same host type and precision. F2's A0 is shared with F1's B only under that condition.
- **Reporting.** Each launching agent reports aggregates in its own STATUS. Science writes the analyses.
