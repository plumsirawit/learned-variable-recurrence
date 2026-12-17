# Track C: feasibility and novelty of failure-conditioned recurrent reasoning (draft, 17 Dec 2026 21:15 CET)

**Hypothesis (owner, 17 Dec).** Recurrent reasoning conditioned on failed and successful mathematical actions,
using Lean feedback, persistent working memory and adaptive computation allocation. It is a candidate, alongside
the alternatives found in the literature review (reports/lit/gaps.md).

## Novelty status (see gaps.md section 2)

- **Already done at the text level:**
  - conditioning a generator on previously failed tactics and their Lean errors (COPRA, VERITAS, Lean Graph
    Search, Goedel-Prover-V2 self-correction, bounded compiler-guided repair);
  - Lean errors as process reward (Kim & Yun).
- **Negative result:** "Repair, Retry, and the Cost of Hindsight" finds no one-step feedback condition that beats
  instruction-only resampling at matched budget.
- **Narrow open gap:** a **learned latent working memory**, a recurrent state carried across the nodes of one
  search and updated by Lean outcomes (success, failure class, new goals). It would be trained end-to-end in a
  small step-level model, with adaptive compute read off the memory (expand, resample, stop). We found no prior
  work at this architectural level; to be confirmed by full reading.

## Why it is plausible here

- 92% of our v1 tactic samples fail (p2_protocol.md). The search discards every failure and its message.
- A memory that learns "what failed here" could shift the sampling distribution within one theorem. Independent
  resampling at temperature 1 cannot.
- Data needed: (state, tactic, Lean outcome or message) sequences per theorem.
  - `m4_search.py` now records them with `log_fail` on train-split searches.
  - P2 round 2 provides a first batch.

## Falsification design (draft)

- **Arms at equal inference compute** (Lean calls and model FLOPs), same base policy, same search:
  1. independent resampling, the baseline;
  2. text-history conditioning (failed tactics and errors in the prompt), the prior-art arm;
  3. latent recurrent memory, the hypothesis.
- **Held out:** miniF2F-valid for choices, miniF2F-test plus our Mathlib test split for the report.
- **Falsified if** arm 3 does not beat both arms 1 and 2 at matched compute (McNemar p < 0.05), or if its gain
  disappears when arm 1 gets the memory's extra FLOPs as extra samples.
- **Scalability:** repeat at two policy sizes (the 5M v1 and a ~50–100M model), and as a budget curve. A gain at
  only one point is not claimed.

## Feasibility risks

- The base policy is weak (7.6% applicable). Memory effects may be invisible below some policy quality. Mitigation:
  also test on a stronger open step-level checkpoint (track B) with a small memory adapter.
- The data volume of failure sequences from P2 is unknown until round 2.
- The full roadmap follows the literature audit (to be completed in track A).
