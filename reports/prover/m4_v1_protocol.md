# M4 v1 protocol: retrieved premises in context, strict atomic track

Frozen 15 Dec 13:11 CET, before any v1 training or search.

## Why

In v0, 97% of searches ended with an empty queue: every sampled tactic failed. The char-level policy cannot name
Mathlib premises. v0 also defined the atomic track by the tactic head only, which let `by grind` through.

## Components

- **Retriever `ret_v0`** (`scripts/train_retriever.py`):
  - dual encoder, 4.8M, trained on 567k (goal, labelled theorem) pairs from the train split, 20k steps, bs 512;
  - corpus: all 278,318 exported Mathlib theorems.
  - Reported: dev R@{1,10,64}, compared with BM25 on the same 3,000 dev records.
  - Retrieval excludes the declaration being proved. Lean itself enforces premise availability: later and
    non-imported declarations fail and are rejected by the file-level check.
- **Policy input:** `goal ⊣ n1 n2 … n16`, the top 16 retrieved theorem names appended after the goal.
  - goal_max 1200 chars, tail-truncated, so the premises are always kept.
  - Otherwise identical to v0: char-level, 5.07M, 30k steps, bs 64, lr 3e-4, warmup 1000, seed 1.
- **Arms:**
  - `tg_atomic_v1`: strict atomic (no automation token anywhere in the tactic) + premises.
  - `tg_atomic_v1np`: strict atomic, no premises. This separates the premise effect from the filter change.
  - `tg_auto_v1`: all tactics + premises. Compared with v0-auto, which has no premises.

## Search and evaluation

- Identical to v0 (`reports/prover/m4_results.md`): all 4,680 top-level test theorems; best-first; k = 8,
  temperature 1.0; 32 expansions; 120 s; 10 s per tactic; file-level verification.
- **Atomic counts:** strict, meaning no automation token anywhere in the verified proof.
- **Secondary:** the same with k = 32, all three arms, to test whether wider sampling helps once tactics are
  valid more often.
- **Reported:**
  - verified counts and the union with the portfolio;
  - the share of searches that end with an empty queue;
  - the share of verified proofs that use at least one retrieved premise;
  - the per-area breakdown.
