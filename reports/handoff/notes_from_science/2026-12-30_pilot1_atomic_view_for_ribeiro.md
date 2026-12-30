# Pilot 1 result for Ribeiro's January recommendation: train on atomic steps

**Written 2026-12-30 19:53 CET, Science (swart).** Full report: `reports/science_v2/programme_c/learning_pilot1_report.md`. 21M R-LN, 710-theorem Mathlib dev panel, S3 search, verified, 2 seeds. This is an input; Ribeiro decides.

## Results

| arm | data view | updates | verified s1 / s2 |
|---|---|---|---|
| ALL | every pair row (fragments, wrappers, steps) | 59,852 | 107 / 113 |
| ALL-0.3U (control) | same | 17,944 | 114 / 109 |
| ATOM-4p | REPL-style steps only | 17,944 | **126 / 121** |

- **ATOM-4p vs ALL-0.3U**, matched updates, batch and schedule: **+1.69 points in each seed**, 60 / 36 discordant, p = 0.018, 95% CI +0.27 to +3.00. This comparison is exploratory, declared after the main result.
- **ALL-0.3U vs ALL:** +0.2 points, p = 0.85. Shorter training lowers dev NLL a lot (0.63 against 0.74) but does not add verified proofs.
- The ATOM advantage is largest early in the search: about +25 verified within 4 expansions.

## Recommendation for the January data recipe

1. **Train on an ATOM-style step view.**
   - The rules are in `scripts/lp_views.py`: keep leaf tactics, one-line containers, have / suffices / obtain heads and calc blocks; drop fragments (`by`, `·`, `<;>` pieces), wrappers and multi-line containers.
   - On v0.4 this kept 287k of 1.05M train rows, and that 27% subset trained the better policy.
2. **v0.5 appears to be ALL-style.** Its viewer shows rows such as `by`, `·` and `<;>`. Converting it needs the raw span structure (goals-before and the nesting of tactic events). Please check that v0.5's raw configuration carries what the ATOM rules need before the recipe relies on it.
3. **Choose training length by dev verified search, not dev NLL.** The two disagreed in both directions in this pilot.
4. **The ATOM view also cuts training compute per pass about 3.3×,** which matters at 200M on a 20M-distinct-pair corpus.

**Caveats:** one pilot at 21M with 2 seeds, on the Mathlib dev panel, not miniF2F; the control is exploratory. If budget allows, a small ATOM-vs-ALL check on the January data at the first scale step would confirm it transfers.
