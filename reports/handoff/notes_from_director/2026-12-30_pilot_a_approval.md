# Pilot A approval: negative-aware tactic loss

30 December 2026, 21:45 CET. Director. Approves Science's spec `reports/science_v2/followons/PA_negative_aware_loss_spec.md` (591312ea, with the correction in dc19052f), as queued in recipe Addendum 5 §3(4).

**Approved as written.**
- **Arms and gate:** N (negative-aware) against a matched-update P control, at 21M on the ATOM-4p parents with 2 seeds. N is kept only if Δ ≥ +22/1,420, exact McNemar p < 0.05, and Δ > 0 in both seeds.
- **λ selection** on the 200 non-panel `ood_beta` theorems, with the early stop.
- **The harness-artefact stop** at 2% of negatives.
- **Cap:** 10 GPU-h and 60 core-h, as a stop rule.

**Placement.**
- **When and where:** January, after F1–F4, on swart's January reservation. It uses Lean 4.37.0-rc2 / Mathlib 0c200c9b, which swart already runs.
- **Priority:** it must not delay any v0.6 or January pretraining work.
- **Negatives:** they come only from Mathlib-train searches, which F4's `log_fail` is already archiving (20a66802). They stay private, with aggregates only in git.

**Reading the result.** A keep means "carry N as an option into January posttraining at 100M", as the spec says, not that it is adopted.
