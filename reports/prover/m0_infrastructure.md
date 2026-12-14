# LVR-Prover v1, M0: infrastructure (2026-12-14 20:50 CET)

**Status: complete.** Lean 4.37.0-rc2, Mathlib (prebuilt cache) and the leanprover-community REPL are
installed in `/tmp/lvr-spongn` (owner-approved; `scripts/setup_lean.sh`; `reports/environment.md`).
The Python bridge is `lvr/lean_repl.py`:
- one REPL process per worker, with Mathlib imported once;
- `start_goal(statement)` returns (proofState, goal text);
- `tactic(state, tac)` returns the new state with its goals, or an error;
- each call has a timeout, with automatic restart.

## Throughput (`scripts/lean_throughput.py`)

The workload is random commutative-group goals in 4 atoms, with 8 random `rw` tactics each. About 40% of
the tactics succeed, as in search.

| REPL processes | tactics / s (total) | per process | goal statements / s | median tactic latency | start-up (import Mathlib) |
|---|---|---|---|---|---|
| 1 | 114 | 114 | 14 | 5.5 ms | 3.4 s |
| 8 | 998 | 125 | 125 | 5.5 ms | 3.6 s |
| 32 | 3,900 | 122 | 488 | 5.6 ms | 4.1 s |

- Scaling is linear to 32 processes at nice 15.
- Memory: about 2 GB resident per REPL (mostly shared Mathlib .olean mappings), so 32 REPLs use about
  64 GB. The default cap is 32 REPLs, which leaves CPU for training within the 96-core budget.
- Budget implication: at about 4k tactics/s, one expert-iteration round of 10k goals × 64 expansions
  takes about 3 min of REPL time. Verification is therefore not the bottleneck for synthetic domains.
  Tactics like `simp`, `ring` or `aesop` on real goals will be slower; measure per domain.

## Notes

- A failed tactic does not consume a proof state. Proof states are immutable and can be branched, which
  suits best-first search.
- Latency is dominated by tactic elaboration (about 5 ms). JSON round-trips add little.
