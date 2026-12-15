# LVR-Prover v1, M4: held-out Mathlib theorems (running log of results)

**Setup** (see `reports/prover/stage3_data_plan.md`):
- Test theorems: file-level split, leakage-audited (5,242). Of these, 4,680 have a top-level `:= by` proof and
  are the evaluation set.
- Search harness: `scripts/m4_search.py`.
  - Proof states come from REPL file mode, in the right file context.
  - Every claimed proof is substituted into a fresh copy of the file and compiled with `lake env lean`. Any error
    or `sorry` rejects it. The check was tested on wrong, `sorry` and `admit` proofs.

## 15 Dec 09:45: automation-alone reference (no learning)

One-shot portfolio, each tactic tried once on the initial goal, in this order:
`rfl, simp, aesop, omega, linarith, norm_num, decide, ring, exact?, tauto, positivity, simp_all, trivial,
assumption, exact le_rfl`. 10 s timeout per tactic, 120 s per theorem.

| track | verified / evaluated | % |
|---|---|---|
| +automation (portfolio) | 148 / 4,680 | 3.2 |
| atomic-only (the atomic tactics in the portfolio: `rfl`, `trivial`, `assumption`, `exact le_rfl`) | 10 / 4,680 | 0.2 |

The first succeeding tactic was `aesop` 102 times, `simp` 26, `rfl` 10, `exact?` 7, `tauto`/`omega`/`simp_all` 1
each.

Two REPL-closed proofs, both `simp` in `Algebra/Group/Units/Basic`, failed the file-level check: the
substituted proof broke a later `calc` in the same file. They are counted as failures.

Mean wall time is 1.1 s per theorem.
