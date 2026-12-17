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

## Final wave-1 result (17 Dec 19:30; all 8 runs done)

The cell format is mean over seeds 0 and 1, with (s0 / s1) in brackets. Values are in %.

**Dev (3,000 records; used for the choice):**

| arm | R@10 | R@64 | MRR@64 | acc R@10 | acc R@64 |
|---|---|---|---|---|---|
| B0bi | 17.4 (17.7/17.2) | 35.1 (35.4/34.8) | 11.2 (11.2/11.2) | 19.2 (19.4/18.9) | 38.9 (39.5/38.3) |
| B1bimp | 17.8 (17.9/17.7) | **36.4** (37.0/35.7) | **11.7** (11.8/11.5) | 19.7 (20.0/19.4) | 39.7 (40.6/38.9) |
| B2gpt | 16.2 (16.1/16.4) | 34.7 (34.8/34.5) | 10.7 (10.6/10.8) | 18.1 (18.0/18.2) | 38.4 (38.4/38.4) |
| B3tied | 17.5 (17.6/17.5) | 35.1 (35.3/34.8) | 11.6 (11.4/11.8) | 19.3 (19.5/19.1) | 38.8 (39.1/38.5) |

Dev reading, with the frozen rule (a difference counts only if the seed ranges do not overlap):
- **B1bimp > B0bi** on R@64 (range 35.7–37.0 vs 34.8–35.4) and on MRR@64. R@10 and the accessible-filtered
  metrics overlap.
- **B2gpt < B0bi** on R@10 (16.1–16.4 vs 17.2–17.7) and MRR.
- **B3tied ≈ B0bi.** It separates only on MRR@64 (11.4–11.8 vs 11.2), not on any recall.
- **Dev choice: B1bimp** (multi-positive InfoNCE).

**Test (3,000 records; read once, after the choice):**

| arm | R@10 | R@64 | MRR@64 | acc R@10 | acc R@64 |
|---|---|---|---|---|---|
| B0bi | 17.0 (17.2/16.8) | 35.6 (36.0/35.3) | 11.7 (11.7/11.7) | 19.1 (19.2/18.9) | 39.2 (39.6/38.9) |
| B1bimp | 17.4 (17.0/17.7) | 35.6 (35.0/36.3) | 11.7 (11.4/11.9) | 19.2 (18.9/19.6) | 39.0 (38.6/39.4) |
| B2gpt | 16.8 (17.1/16.5) | 34.2 (35.0/33.4) | 11.7 (12.1/11.3) | 18.6 (18.9/18.3) | 38.0 (38.6/37.4) |
| B3tied | 17.2 (17.4/17.0) | 34.7 (35.0/34.3) | 11.6 (11.6/11.6) | 19.0 (19.1/18.8) | 38.1 (38.5/37.7) |

**Verdict.**
- **The dev-chosen B1bimp does not beat B0bi on test.** R@10 is +0.4, R@64 0.0, MRR 0.0, and all ranges
  overlap. The dev gain of the multi-positive loss does not replicate, so the claim is "no evidence that
  multi-positive InfoNCE helps".
- The causal GPT-style encoder is slightly worse on R@64 on both splits (−0.4 dev, −1.4 test), but its seed ranges
  overlap B0bi's on test.
- **The weight-tied recurrent encoder (the LVR-style arm) matches the untied encoder at matched parameters**
  (test R@64 34.7 vs 35.6, overlapping). Recurrence buys nothing here, at about 1.6× training compute per step.
- All neural arms beat BM25 v2 on dev (R@64 ≈35 vs 26.8).
- The parameter count in result.json is 4.98M (B0–B2) and 5.04M (B3). The 4.80M in the arm table above was
  an estimate.
- Wall-clock is not comparable across arms: the runs shared the GPU with different jobs.

**Downstream.**
- The protocol evaluates only the dev-chosen arm downstream. With no test gain over ret_v0's recipe (B0), and
  with the prover's binding constraint being tactic applicability (P1 headroom check: 7.6% of sampled tactics
  apply), a downstream search with B1bimp is **not run now**. It is listed as a cheap optional item if a later
  policy makes retrieval the bottleneck.
- Wave 2 (hard negatives, reranker, and so on) stays reduced to cheap items and is not scheduled.
