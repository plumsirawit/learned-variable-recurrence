# E35 · Cheap controls for the E34 ranking gain

E34 beat recency and shortest first. Those controls ignore goal content. Keep exactly its eight recent-name candidates. Compare four goal-conditioned rankings without fitting. Break ties by recency. Use the original E33 replay data without additional Lean calls. All sites have already contributed to strategy development. No tuning after inspecting results.

1. Order candidate names by whether the full name or final qualified part occurs as an identifier in the goal conclusion.
2. Split name and goal identifiers at underscores, dots and camel-case boundaries, case-fold and keep pieces of two or more characters. Use set F1 overlap.
3. Use set F1 on whitespace-free case-folded character trigrams of the candidate name and goal conclusion. This allows partial matches without a tokenizer.
4. Filter the original E33 earlier-header ranking to the same eight recent names before scoring depth.

Use the same 1, 2, 4 and 8 slot budgets as E34, reporting marginal sites beyond each frozen symbolic union and early-exit checks. Compare first-slot paired effects with both 11M short C seeds. This is the same conventional student used for E34 cost reporting. Other models' outcomes remain available. Include extraction and ranking timing but exclude shared site preparation and report generation from the selector cost. No claim of zero cost for evaluating additional source context.

## Outcome · 08:56 UTC

Each cell is total / extra beyond the prior symbolic union on the first attempt. Every policy must reach 75 / 32 and 59 / 18 respectively after eight slots.

| Ranking | Main | Additional |
|---|---:|---:|
| Exact goal name | 56 / 20 | 49 / 13 |
| Name pieces | 57 / 21 | 44 / 12 |
| Trigrams | 53 / 19 | 48 / 14 |
| Earlier header | 38 / 11 | 32 / 7 |
| 11M C seed 29 | 61 / 21 | 53 / 14 |
| 11M C seed 41 | 60 / 22 | 49 / 13 |

The model gained 5 / 4 and 4 / 0 overall versus exact matching. All four paired file intervals included zero. Additional proof differences over the prior symbolic union were +1 / +2 and +1 / 0. At two slots exact matching reached 67 / 54 overall, with 27 / 16 extras. 11M C reached 68–69 / 55 overall, with 26–27 / 15–16 extras. The four lexical orderings combined used 1.03 / 1.04 CPU seconds for extraction and scoring, plus common panel and reporting overhead. One can exploit the conclusion without learning a student. The strong E34 comparison with recency alone overstates the marginal value of this neural ranking. Use exact matching and character pieces in future controls. Assess an end-to-end benefit before paying to score every candidate with a larger model.

Reproduce via `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.lexical_rank`. Preserve the E33, E34 and fresh-suffix verification records.
