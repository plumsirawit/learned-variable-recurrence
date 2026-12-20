# E39 · How many names per verifier call?

## Freeze · 20 December

The E35 exact-spelling rule closed much of the gap to neural ordering. E33 paid one expensive cold Lean run per named argument. Can we retain proof coverage while reducing calls, or increase coverage by using more names in the same number of calls? This is a symbolic control for search, with no student training. Reuse only the original and additional 512-site development panels. No E37 outcomes, held-back remainder, locked splits or reference actions.

* Order the eight most recent names as in E35. Compare one name per simp, adjacent pairs and adjacent groups of four. Compare all eight names with 8, 4 or 2 calls at most. Also compare the first one and first two slots. Include empty slots and grammar failures in the site denominator. No alternate retries for an invalid group.
* For expansion, rank all earlier names by exact match with recency tie breaks. Try eight groups of one, two or four, at most 8, 16 or 32 distinct names. Never inspect the target or later declarations to choose names. Keep candidate order stable and permit a shorter final group. Measure extra proofs beyond the original automation and the full E33 union. Compare early-exit calls, calls at fixed slot budgets and paired differences by file. Budget equalization by actual unique scripts is secondary because a broader group can cost more to verify.
* Use the same grammar and finisher as E33. Require two clean passes plus suffix replay and exact script identity. Cache within this experiment and independently reproduce E35 single-name results. A disagreement requires investigation. Report any timeouts. First and second checks enter standalone script costs. Charge suffix checks in the actual CPU ledger. Results are exploratory on development data. No selection of an E37 policy from these results.

Run `THREADS=1 CORES=16-20 bash track_d/cpu.sh track_d.premise_groups main` and repeat with `additional`. Use shared E25 slots after E30. No GPU.

## Results · 13:11 UTC

The two panels have 512 sites each. Cells list main / additional, with all empty slots retained. Near reorders the latest eight names. All promotes exact goal matches over the entire earlier prefix and fills by recency. The width is the number of arguments per simp call. All policies stop after at most eight slots.

| Pool and width | One slot | Two slots | Final | Extra over automation | Extra over E33 union | Distinct calls | Early calls |
|---|---|---|---|---|---|---|---|
| Near 1 | 56 / 49 | 67 / 54 | 75 / 59 | 32 / 18 | 0 / 0 | 3,667 / 3,661 | 3,252 / 3,351 |
| Near 2 | 61 / 51 | 66 / 53 | 72 / 58 | 29 / 18 | 0 / 3 | 1,852 / 1,847 | 1,681 / 1,715 |
| Near 4 | 63 / 53 | 71 / 58 | 71 / 58 | 29 / 18 | 2 / 4 | 942 / 943 | 887 / 901 |
| All 1 | 63 / 61 | 75 / 66 | 88 / 73 | 36 / 23 | 2 / 3 | 3,665 / 3,663 | 3,174 / 3,263 |
| All 2 | 71 / 67 | 80 / 69 | 89 / 75 | 37 / 26 | 6 / 8 | 3,417 / 3,354 | 2,927 / 2,945 |
| All 4 | 71 / 67 | 82 / 72 | 90 / 78 | 37 / 29 | 9 / 11 | 2,957 / 2,861 | 2,557 / 2,500 |

**Wider retrieval helped.** All 1 versus Near 1 gained 13 / 14 and lost zero on each panel. File-cluster 95% intervals were [1.09,4.19] and [1.48,4.07] percentage points. Close to equal call counts, the added context accounts for the difference. The newly retrieved names may already occur in a goal. These comparisons alone do not establish that all the additional context was necessary.

**Grouping has a tradeoff.** Near 4 retained 71 of 75 and 58 of 59 in aggregate with about a quarter as many calls. Specific scripts differed. It gained 2 / 4 sites while losing 6 / 5. At matched per-site calls it solved 71 versus 65 and 58 versus 52. All 4 versus All 1 gained 14 / 11 while losing 12 / 6. Both file intervals spanned zero. The first-slot gain over All 1 was 8 / 6. At eight slots All 4 had 9 / 11 proofs beyond the entire E33 union. It cost 9,701 / 10,368 summed verifier seconds compared to 10,891 / 11,524 for All 1. An early-exit portfolio can exploit the disagreement but has to pay for additional calls.

All 627 / 534 distinct positive scripts passed fresh suffix replay. Every original E33 recency decision agreed in the independent single-name run. Two unique timeouts on the additional panel counted as failures across four affected arm slots. The two runs consumed 35,855.50 / 38,041.10 CPU seconds over 803.73 / 882.81 elapsed seconds. No GPU. Exact-spelling retrieval over the full prefix should be a reference for any future neural comparison with that context.
