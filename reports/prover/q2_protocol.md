# Q2 protocol: LVR-Retriever wave 1 (encoders and multi-positive loss)

Frozen 16 Dec 07:35 CET, before any Q2 neural run. Plan: `plan_review3.md`. Trainer:
`scripts/train_retriever.py`.

## Benchmark (v2 data)

- **Corpus:** all 332,634 theorems of Init, Std, Batteries and Mathlib (`premises_all.jsonl`).
- **Labels:** `premises2` (accessibility-aware resolution).
- **Selection set:** a fixed seed-0 sample of 3,000 labelled dev records.
- **Final report:** a fixed seed-0 sample of 3,000 labelled test records, never used for choices.
- **Metrics:**
  - R@{1,10,64} (fraction of gold found), any@{1,10,64}, MRR@64;
  - all repeated with **accessibility filtering** at evaluation (`acc_*`): the retrieved list is restricted to
    premises importable from the record's file, re-ranked from the top 512.
- **Non-neural baseline:** BM25 on the same v2 dev sample: R@10 15.8, R@64 26.8, any@64 37.2.

## Wave 1 arms (`configs/q2_wave1.jsonl`; seeds 0 and 1; 20k steps; bs 512; lr 5e-4; warmup 1000)

Each arm changes one factor against B0.

| arm | encoder | loss | params |
|---|---|---|---|
| B0bi | bidirectional transformer, mean pool (= ret_v0 recipe) | single-positive InfoNCE | 4.80M |
| B1bimp | same | **multi-positive** InfoNCE (all gold of a record are positives; never negatives) | 4.80M |
| B2gpt | **causal (GPT-style)**, last-token pool | single-positive | 4.80M |
| B3tied | **weight-tied recurrent**: 1 block × 4 applications at d416 | single-positive | 4.75M |

## Wave 2 (separately frozen later)

- Graph encoder over Lean Expr trees (needs a structured Expr export).
- Hard negatives (BM25 and self).
- Accessibility filtering at training time.
- Cross-encoder reranker over the top 64.
- Tactic-conditioned retrieval (query = goal + tactic head/template).

## Reading

Mean ± range over the 2 seeds, dev for choices and test for the report. A difference counts only if it exceeds
both seeds' spread. Downstream use (prover search) is evaluated only with the arm chosen on dev.

**Scheduling note, 16 Dec 10:20 (no protocol change).** Q3 has priority. After the seed-0 B0/B1 pair, the remaining
six runs are held (`HOLD_Q2`: a new process exits before creating its run directory). They are relaunched one at a
time after the first Q3 search pair. Same specs.

**Seed 0 progress (16 Dec 23:15), dev split.** Columns are R@10 / R@64 / MRR@64 / accessible-filtered R@10 / accessible-filtered R@64:

| arm | R@10 | R@64 | MRR@64 | acc R@10 | acc R@64 |
|---|---|---|---|---|---|
| BM25 v2 | 15.8 | 26.8 | – | – | – |
| B0 bidirectional | 17.7 | 35.4 | 11.2 | 19.4 | 39.5 |
| B1 bidirectional + multi-positive | 17.9 | 37.0 | 11.8 | 20.0 | 40.6 |
| B2 GPT-style (causal, last-token pool) | 16.1 | 34.8 | 10.6 | 18.0 | 38.4 |

B3 (tied recurrent) s0 is running, followed by all seed-1 runs. Choices are made on dev; test is reported only in the final table.

### Seed-0 dev, B3tied added (17 Dec 11:00)

| arm | R@10 | R@64 | MRR@64 | acc R@10 | acc R@64 |
|---|---|---|---|---|---|
| B0bi | 17.7 | 35.4 | 11.2 | 19.4 | 39.5 |
| B1bimp | 17.9 | 37.0 | 11.8 | 20.0 | 40.6 |
| B2gpt | 16.1 | 34.8 | 10.6 | 18.0 | 38.4 |
| B3tied (weight-tied ×4, d416) | 17.6 | 35.3 | 11.4 | 19.5 | 39.1 |

B3tied ≈ B0bi on seed 0 (tied recurrence neither helps nor hurts at matched parameters; it costs ~1.6× the
training wall-clock: 12.3 h vs ~8 h). Seed-1 runs started 10:46 (B0bi_s1 first, maxj 1). Choices wait for seed 1.
