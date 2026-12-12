# H-cap: hand-constructed looped models (weight-space programming)

No SGD, no teacher. Code: `lvr/construct.py`. Evaluated on the frozen **v1** dev splits.
"Programmable variant": no LayerNorm, one-hot positions, near-hard attention (scale 60), ReLU MLP.
The recurrent block R is one fixed function applied k times; there is no step input.

| task | construction | depth policy | dev IID EM | dev OOD EM | nonzero params (dense) |
|---|---|---|---|---|---|
| T1 pointer chasing (h 1–8 / 9–16) | E: 2 copy heads; R: 1 lookup head + 97-unit ReLU MLP | upfront head reads the hop count, k = h | **1.000** | **1.000** (k = 9–16, never seen) | 710 (135k) |
| T4 terminal chasing | same R; TERM makes the state absorbing | constant k = 16 (upper bound) | **1.000** | **1.000** | 742 (135k) |

Findings (2026-12-12):
- Gate-I style recurrence with an upfront depth head can represent T1/T4 exactly, with
  perfect length extrapolation, using < 1k nonzero weights: 2,800x fewer than the 2M budget.
  The v1 failure of every trained model is therefore a learnability failure, not a capacity one.
- Absorbing states turn "predict the exact depth" into "predict an upper bound". Overshooting
  costs compute only, not correctness. This is a design principle for adaptive-depth models.
- Caveat: R addresses table rows by *position* (rows are canonical, vertex s at slot 2+2s).
  That is legal for v1 because the layout is fixed, and trained models could use it too. A
  content-addressed variant (needed if rows were shuffled) is still to be built.
- Still to do: T2 (permutation words: one letter per iteration, with a step pointer kept in the
  state), T3 (iterative innermost-subexpression reduction; likely Gate III), and LayerNorm-
  compatible variants inside the real `lvr.models` blocks.
