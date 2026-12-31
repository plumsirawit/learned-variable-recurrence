# E40 · A small trained control for E37

## Freeze · 20 December before E37 verification

E37 uses a Transformer to learn from pairs of verified and rejected actions. The competing approach is to fit a linear ranking directly to those pairs, using only the goal and the same candidate name and position. Compare against E35 exact matching and E37 P and S at each width and paired seed. No pretrained representations, file labels, human target features or auxiliary Lean calls. No change to the primary E37 comparison. Use the same 256-site primary panel and two secondary panels. No outcome access while fitting. Store all E40 orders before reading E37 results and require E37's complete receipt before joining.

Train on exactly the E37 eligible sites after the human compatibility exclusion. Enumerate all E36 confirmed positive × Lean-error pairs for each site, weighting sites equally. This uses all the alternatives once per objective evaluation. The Transformer samples from this pool and also gets imitation updates. No claim of equal training compute. Use double precision CPU LBFGS with a fixed .001 L2 penalty on the mean pairwise logistic loss, zero initialization, 100 iterations at most, no development tuning. Report training accuracy and unregularized loss only as fit diagnostics.

Use normalized position, reciprocal rank, length capped at 64, qualification, underscore count capped at eight, prime marker, and exact name or leaf match, name-piece Dice overlap and character trigram Dice overlap in each of the conclusion and full goal. Recency breaks ties. Compare with a variant omitting goal features. No candidate filtering by Lean status. Preserve all slots including invalid ones. Report first-slot total and beyond automation with paired file intervals, deeper coverage and simulated verifier budgets. This tests whether verified selection needs a large decoder under such a narrow action representation.

Run `bash track_d/pair_control_watch.sh`. It waits for E37's full audited training manifest. CPU tests checked exact and leaf ordering, ties, unsupported inputs, the pairwise gradient direction and a deterministic one-dimensional optimum. Fit and scoring use the frozen goal, name and proposal order only. Write predictions privately before joining the checks. No extra GPU budget.

## Held-out results · 14:31 UTC

The training selector used all 6,304 pairs at 925 sites. The position and spelling prior reached .740 weighted training accuracy and .508 unregularized loss. Adding goal features gave .862 and .297. Extraction and both fits took 1.90 CPU seconds within a 5.23 CPU-second process. The orders were frozen before E37 training and before joining the proof labels. All paired comparison baselines matched E37 exactly. Joining and checking the 20 checkpoint identities took another 29.50 CPU seconds.

| Panel | Prior at 1 | Linear 1 / 2 / 4 / 8 | Extra 1 / 2 / 4 / 8 | Exact at 1 | CPU seconds to score both models |
|---|---:|---|---|---:|---:|
| New, 256 | 22 | 33 / 35 / 35 / 37 | 6 / 7 / 7 / 8 | 33 | .111 |
| Main, 512 | 39 | 58 / 66 / 72 / 75 | 22 / 26 / 31 / 32 | 56 | .205 |
| Additional, 512 | 37 | 49 / 55 / 56 / 59 | 13 / 17 / 18 / 18 | 49 | .212 |

The linear model exchanged one primary first-slot win and one loss versus exact goal matching, with a 95% paired file interval of [−1.18,1.16] percentage points. Exact matching had one more proof outside automation. At two slots the linear model reached 35 versus 34 for exact and 35 for the four E37 pairwise students. The linear model exhausted the same 37 eligible sites with 1,678 early-exit calls at eight. No expensive ranker is justified on the primary comparison. Keep direct spelling as the first reference. Test a wider action pool before attempting more optimization on these eight proposals.
