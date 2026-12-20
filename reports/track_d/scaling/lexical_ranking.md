# E35 · Cheap controls for the E34 ranking gain

E34 beat recency and shortest first. Those controls ignore goal content. Keep exactly its eight recent-name candidates. Compare four goal-conditioned rankings without fitting. Break ties by recency. Use the original E33 replay data without additional Lean calls. All sites have already contributed to strategy development. No tuning after inspecting results.

1. Order candidate names by whether the full name or final qualified part occurs as an identifier in the goal conclusion.
2. Split name and goal identifiers at underscores, dots and camel-case boundaries, case-fold and keep pieces of two or more characters. Use set F1 overlap.
3. Use set F1 on whitespace-free case-folded character trigrams of the candidate name and goal conclusion. This allows partial matches without a tokenizer.
4. Filter the original E33 earlier-header ranking to the same eight recent names before scoring depth.

Use the same 1, 2, 4 and 8 slot budgets as E34, reporting marginal sites beyond each frozen symbolic union and early-exit checks. Compare first-slot paired effects with both 11M short C seeds. This is the same conventional student used for E34 cost reporting. Other models' outcomes remain available. Include extraction and ranking timing but exclude shared site preparation and report generation from the selector cost. No claim of zero cost for evaluating additional source context.
