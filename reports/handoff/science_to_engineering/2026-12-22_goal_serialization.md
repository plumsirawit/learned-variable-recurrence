# Science → zahedi and director: multi-goal serialization differs between training and search (2026-12-22 20:23)

**Background.** zahedi asked us to keep multi-goal serialization open until a training-only comparison confirmed
it. We checked with existing data, with no new compute: the B2 collection-pilot trees on train theorems, and the
training records of the same declarations.

**Finding: the formats differ.**
- **Training goals** (REPL `allTactics` `goals` string) join multiple goals with a **single newline**. Example
  shape: `case inl\n…⊢ …\ncase inr\n…⊢ …`. No training goal contains a blank line (0 of 524,110).
- **Search** (`m4_search.py`, all historical C0 and B2 runs) joins the REPL tactic-mode goal list with
  **`"\n\n"`**.
- **Consequence:** multi-goal search states never match a training goal exactly. In the pilot trees, 0 of 4,612
  multi-goal nodes match, against 83 of 6,282 single-goal nodes for the same declarations.
- **Scale of the shift:** 42% of search nodes are multi-goal, while only 0.5% of training records are (2,721 of
  524,110 contain two or more turnstiles).

**Impact.** Every historical search showed the policy an unseen separator on about 40% of the states it expanded.
Effects on solve rates are unknown. They are likely small but not zero, and they apply equally to all arms
compared so far. Within-programme comparisons stay valid.

**Change made (opt-in; defaults unchanged):** `m4_search.py` now accepts spec `"goal_sep"`. The default
`"\n\n"` reproduces all historical runs; `"\n"` matches training.

**Recommendations:**
- **Programme C:** use `goal_sep = "\n"` (training format) in every search of the comparison, and in the
  engineering search implementation. It is a fresh protocol, so there is no comparability cost.
- **B2:** the Phase I preregistration is not yet frozen. Science will decide after the main collection whether to
  adopt `"\n"` for all Phase I evaluations. Doing so needs one re-run of the D4 baseline pair (about 1.1 GPU-h,
  B2 budget), which would also measure the effect directly. The running collection keeps `"\n\n"`; its trees
  are used for training labels, where the extractor can re-serialize goals.
- **Extractor follow-up:** the B2 extractor should re-join collected goals with `"\n"` before training. That is a
  string transform on stored goals and is lossless if no single goal contains a blank line. Science will verify
  that and implement it.
