# miniF2F (Lean 4) results: running log

**Source and harness.**
- Statements: yangky11/miniF2F-lean4 (written for Lean v4.24), 244 Test and 244 Valid problems.
- Harness: `scripts/minif2f_search.py`.
  1. Each statement is elaborated in our Lean 4.37-rc2 + Mathlib REPL.
  2. Search starts from the resulting goal.
  3. Every found proof is substituted for `sorry` in the original problem file, and the file is compiled with
     `lake env lean`. Any error or `sorry` rejects the proof.
- Verifier tested: it accepts `omega` on mathd_algebra_144 and rejects `norm_num`, `rfl`, `simp` and `sorry`
  there.
- No miniF2F problem was used for training or tuning. Valid is reserved for later selection.

## 15 Dec 16:10: automation-alone reference (no learning)

- One-shot portfolio, the same tactic list as for Mathlib.
- 30 s per tactic and 300 s per problem. The Mathlib reference used 10 s per tactic.

| split | elaborated | verified | % of all |
|---|---|---|---|
| Test | 242 / 244 | **63** | 25.8 |
| Valid | 244 / 244 | **60** | 24.6 |

- First successful tactic:
  - Test: `rfl` 24, `linarith` 17, `omega` 14, `aesop` 6, `simp` 1, `exact?` 1.
  - Valid: `rfl` 22, `linarith` 13, `omega` 13, `ring` 5, `aesop` 4, `decide` 2, `norm_num` 1.

  Many `mathd_*` problems are closed numerals that evaluate by `rfl` or `decide`.
- **Two Test statements did not elaborate** in the REPL (`maximum recursion depth`): imosl_2007_algebra_p6 and
  algebra_sum1onsqrt2to1onsqrt10000lt198. The files set `maxHeartbeats 0`; the REPL uses defaults. They count as
  failures in "% of all".
- **Atomic-only:** `rfl`, `decide` and `trivial` are atomic in our classification; `decide` is borderline,
  because it is a decision procedure. A strict atomic figure follows with the neural results.

The neural search (v0 and v1 policies, same search as the Mathlib protocol) starts automatically after the v1
Mathlib searches.
