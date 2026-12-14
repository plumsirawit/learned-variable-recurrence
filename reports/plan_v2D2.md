# v2-D2 plan (DRAFT, not preregistered): equational rewriting in the positive braid monoid

Status: draft 2026-12-14 15:55 CET, written while D1 runs. The design is finalised and frozen only after
the D1 verdicts are in.

## Task

Prove `s = t` in the positive braid monoid B⁺ₖ by rewriting, with these axioms:
- far commutation: σᵢσⱼ = σⱼσᵢ when |i − j| ≥ 2;
- braid relation: σᵢσᵢ₊₁σᵢ = σᵢ₊₁σᵢσᵢ₊₁.

Both axioms preserve word length, so every equivalence class is finite. BFS over the class of `s` gives
the exact rewrite distance d(s, t) and every optimal first move. This is a small, exact analogue of
`rw`-style equational proving: the action is (axiom instance, position). A step is checked trivially: the
proposed word must be a single legal rewrite of the current one.

Feasibility probe (200 random words each, scratch script):

| k, length | class size (median / 90% / max) | eccentricity (median / max) | BFS time |
|---|---|---|---|
| B⁺₄, length 8 | 18 / 35 / 90 | 6 / 14 | <0.1 s |
| B⁺₄, length 12 | 113 / 762 / 2100 | 13 / 28 | 0.5 s |
| B⁺₅, length 12 | 505 / 2195 / 10296 | 17 / 36 | 1.9 s |

## Extrapolation axes, kept separate (unlike pancake, a longer word adds no unseen tokens)

1. Proof length d, at fixed word length.
2. Word length n, at fixed d: tests a local, position-free step.

## Arms (each step is goal-conditioned on t)

- **P-S / P-L (policy):** choose the (axiom, position) action; the environment applies it. Same S/L
  architectures as D1, so the D1 loop-vs-stack result carries over or fails to.
- **W (LVR proper, after v2-C):** the network writes the next word itself on a local ±1 band (the v2-C LR
  step) and emits HALT when the current word equals t. Nothing is hand-coded except tokenisation.
  Per-iteration supervision is an optimal trace. This arm must both choose and execute every step.
- **Search control:** P-S + beam/best-first at matched block applications (as H5d).

## Supervision ladder (the C2 question in a decision setting)

Full optimal traces → k traced instances + verified self-training (successful rollouts reach t; every step
is checked locally) → outcome-only. Trajectory validity is exact here, so the C2 shortcut problem (right
answer, wrong path) cannot occur.

## Open design points (decide after D1)

- If D1 shows no benefit from extra continuous iterations, drop P-L and spend the budget on W vs P-S.
- B⁺₄ only at first (3 generators); B⁺₅ as a size-transfer test.
- Sample (s, t) pairs uniform over distance, not uniform over words, to avoid easy pairs.
