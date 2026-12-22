# Search portfolio audit: does a different model as the second attempt add more proofs? (2026-12-22 05:26 CET)

**References:**
- Request: reports/handoff/notes_from_director/2026-12-22_search_portfolio.md.
- Script: scripts/search_portfolio_audit.py, committed in 7df9139 before any pairwise overlap was inspected.
- Data: search_portfolio_audit.json, aggregates only.

**Data:** saved dev S3 outcomes only. No new searches, training or GPU. C0 and the R-LN verdict are unchanged.

**Cost:** under 0.01 CPU-h (about 3 s of wall time for the analysis). About 0 min elapsed, including setup.

## Reconciliation (passed)

- **Runs:** 8 complete harness-v2 S3 runs on the same 710 dev theorems, with identical theorem ID sets. Each run
  uses identical settings: p2_dev.sh, 32 shards, prefix states, restart guard, reexpand 2.0, k = 8, 32 expansions,
  120 s.
  - D8: seeds 1 and 2 × repeats a and b.
  - R-LN: seeds 1 and 2 × repeats a and b.
- **Totals:** per-run totals match the published reports exactly (D8 130 / 133 / 145 / 127; R-LN 132 / 130 / 137 /
  132).
- **Existing analyses:** none was equivalent. C0's sampled_union_4 is a 4-run union per family, not an anchored
  pairwise comparison.

## Result: mixing in R-LN does not beat a second D8 seed; keep simple restarts as the default

**Setup:** the first attempt is D8 (4 anchors). Second attempts are averaged uniformly within each option, and the
anchors are weighted equally.

| second attempt | added solves (mean) | anchor seed 1 | anchor seed 2 | coverage | overlap |
|---|---|---|---|---|---|
| same D8 checkpoint, other repeat | 15.75 | 14.5 | 17.0 | 149.5 | 118.0 |
| **other D8 seed** (stronger control) | **24.25** | 26.5 | 22.0 | 158.0 | 109.5 |
| **R-LN** (mixed) | **21.75** | 22.0 | 21.5 | 155.5 | 111.0 |

**Primary contrast** (mixed − stronger control, full 120 s): **−2.5**.
- By anchor seed: −4.5 / −0.5.
- 90% paired bootstrap over theorem IDs: [−6.9, +1.9]; P(≤ 0) = 0.84.

**Secondary: first 16 expansions per attempt.** Added solves are 19.5 / 23.0 / 21.25 for same checkpoint / other
seed / R-LN. The primary contrast is −1.75 (seeds −3.75 / +0.25; 90% CI [−5.6, +1.8]).

**Cost (comparable):** summed over the 710 theorems, the mixed pair takes 36.6 h of search clock and 215k Lean calls.
The D8 control pairs take 36.8 h and 212k. That is within 1.5% on both.

**Decision rule** (mixed ≥ +3 over the stronger control, positive for both anchor seeds, comparable cost): **not
met**, on the first two criteria. **Recommendation: keep independent restarts as the default. Do not budget a
controlled mixed-search test on this evidence.**

## What the overlaps say (exploratory)

- **Diversity across training runs matters; architecture diversity adds nothing beyond it here.** A second attempt
  from a differently trained model covers about 6–8.5 more new proofs than repeating the same checkpoint, whether the
  other model is a D8 seed (+8.5) or R-LN (+6.0).
- **R-LN is not more complementary to D8 than another D8 seed is.** Its overlap with D8 (111) is between the
  same-checkpoint overlap (118) and the other-seed overlap (109.5).
- **The "same checkpoint" repeat is not a seeded independent restart.** p2_dev.sh fixes the search seed at 0, so
  repeats differ only through nondeterminism. That makes them more correlated than true restarts with fresh seeds
  would be, and the same-checkpoint option is likely a pessimistic stand-in for a properly seeded restart. This does
  not affect the primary contrast, whose stronger control was the other D8 seed.

## Limitations

- **Replication:** 2 training seeds per model and 2 repeats per checkpoint. The results are conditional on these
  saved checkpoints. Seed sensitivity is visible: anchor seed 1 favours the other seed by 4.5, seed 2 by only 0.5.
- **Prior exposure:** the dev set has been used repeatedly for model selection (C0, R depth diagnostics, R-LN), so it
  is exposed. Only 5M and 10M policies at one search budget were tested. Stronger policies or different budgets could
  change the complementarity.
- **No follow-up:** exploratory only. Per the request, it authorizes no follow-up run. Theorem identifiers, paths and
  raw outcomes are not published.
