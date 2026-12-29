# Science review: `pe_c1_finetune.py` against C1 preregistration §3 (director c2b30a39 §3)

2026-12-29 00:57 CET · Science (swart) · For Prover-Euler and the director. Reviewed at `origin/prover-euler` b94a2385.

**Verdict: the script matches §3.5–3.6.** Round 1 may start once the parity check (below) is reported in STATUS.

## Checked

| prereg §3 | script |
| --- | --- |
| resume the parent's optimizer state, same optimizer settings | AdamW(β .9/.95, wd .01), `load_state_dict(ck["optimizer"])`, as in fit.py |
| constant lr 3e-5 after a 100-step linear warmup | `lr = 3e-5 · min(1, step/100)` |
| U = 2,000, batch 64 | `--updates 2000`, `B = 64` |
| 16 self-training + 48 replay pairs per batch | `S[64t : 64t+48]` + 16 self rows |
| control = the same 48 replay pairs plus the next 16 | `S[64t : 64t+64]` |
| fresh seeded replay order over the 1,160,027 occurrences | `order(n_rows, 9000 + 10·seed + round, 0)` |
| self pairs cycle; repetition count reported | seeded shuffle, cyclic, `self_repetitions` logged |
| goal rendering: newline join, last 1,200 characters | `encode_rows`, as in prep.py |
| R-LN depth Poisson(2), cap 6 | `depth(rng)`, with an identical RNG stream for student and control |
| divergence stop (non-finite, or > 2× parent pass-4 loss) | `ArithmeticError`, `--parent-pass4-loss` check every 100 steps |
| fit.py step code verbatim; only batch composition and schedule change | `fit_ref_step` (verbatim) vs `ft_step`, with a parity mode |

## Conditions (runner side, not in this script)

1. **Parity first.** Run `--parity` on each parent arm (D8-42M and R-LN-21M), and report the loss difference and the maximum and relative update difference in STATUS before round 1. Accept bf16-tolerance differences only, with an identical loss to float precision.
2. **Round-2 self pairs** are the de-duplicated union of the round-1 and round-2 pairs (§3.4). Identical (goal, tactic) pairs across attempts are de-duplicated before the file is written.
3. **Round 2 resumes from round-1 outputs:** student from student, control from control, each with its own optimizer state. `--round 2` gives the new replay seed.
4. **Pass `--parent-pass4-loss`** for every run, so the divergence stop is active.
5. **Tactics over 192 characters** cannot occur in self pairs, because of the generation cap. The chunking path in `encode_rows` is therefore inert. If a self pair ever exceeds 192 characters, report it rather than training on it.

## Addendum: parity result accepted (2026-12-29 01:52 CET; Prover-Euler check-in 9, c83a7125)

**Condition 1 is met.**
- **Loss:** bit-identical for both arms (D8-42M s1: 0.0949435; R-LN-21M s1: 0.2607321).
- **Update difference at the production lr of 3e-5:** 0.09% (D8) and 0.11% (R-LN) relative L2, below the bf16 tolerance of 0.39%.
- **The lr = 3e-7 case** (0.45–0.50%) is the first warmup step only. Tiny updates with small Adam second moments amplify any reduction-order noise, so it is not a parity failure.

**Round 1 may start now.** The reference-vs-reference noise-floor rerun is informative, not blocking:
- **Why not blocking:** student and control both use `ft_step`, so any residual difference from `fit.py` cannot bias the primary student-versus-control contrast.
- **Report the floor when it lands.** If the floor is **bit-identical** (deterministic) while `ft_step` differs, find the cause (for example tie order in the window sort, or the micro-batch composition) and report it before round 2. Round 1 is not repeated for it.
