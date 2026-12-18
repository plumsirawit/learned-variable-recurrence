# Track C: feasibility and novelty of failure-conditioned recurrent reasoning (draft, 17 Dec 2026 21:05 CET)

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

## Failure-log data check (18 Dec 2026 05:04 CET; partial P2 round-2 dump, +auto shard 0, 519 train theorems)

- scripts/fail_extract.py turns a tree dump into one record per tactic attempt: goal, tactic, log-prob, ok/failed,
  Lean message or child goal, on-proof-path flag. It reads dumps that are still being written.
- 519 theorems → 626 applicable and 7,218 failed attempts (8% applicable, as in the search stats).
- Error mix: unknown identifier/constant 30%; `internal exception abortTactic` 24%; `simp` made no progress 6%;
  parse/unknown tactic 11%; rewrite pattern not found 3%; type mismatch 5%; long tail.
- **Data-quality caveat:** `abortTactic` mostly comes from `rw [...]` / `all_goals` / `have` whose term failed
  to elaborate. The REPL's tactic mode then returns only the abort and **drops the real diagnostic** (checked
  directly: `rw [h']` with unknown `h'` gives only "internal exception abortTactic"). For about a quarter of the
  failures the message carries no information beyond "failed". If H1/H2 need the diagnostic, re-elaborate those
  attempts offline in command mode (theorem + tactic), on CPU, after the search. This changes no search result.
- "Unknown proof state" (1.4%) is a REPL state loss after a restart; these attempts are infrastructure noise and
  are excluded from training data.
- Hallucinated names dominate (30% + most of the 24%). This is direct evidence for H2 (an applicability or
  name-existence check before calling Lean) and suggests that a large share of the failure "signal" H1 would
  learn from is "this premise name does not exist", which retrieval-constrained decoding could remove more cheaply.
  H1's falsification arms must include that cheaper alternative.

## Round-2 failure dataset (18 Dec 2026 09:32 CET)
- /tmp/lvr-spongn/trackC/r2_{atomic,auto}_attempts.jsonl.gz (scripts/fail_extract.py over the full P2 round-2 dumps;
  train split only, 17,692 theorem searches per track).
- atomic: 31,908 applicable / 303,173 failed attempts; +auto: 25,116 applicable / 260,024 failed.
- Error mix as in the shard-0 look: unknown identifier ~22–29%, abortTactic-style (no diagnostic) inside "other",
  parse ~10%, type mismatch ~5–6%.
- This is the H1/H2 training pool. Dev/test theorems never enter it.

## How much would a cheap name check catch? (18 Dec 2026 11:19 CET; CPU, round-2 failure dataset)
For failures with "Unknown identifier/constant `X`": is X a dotted suffix of any of the 445k exported Mathlib/core
names, or does it occur in the goal text?

| track | failed attempts | unknown-name failures | X exists under some namespace | X occurs in goal | X nowhere (a lexical filter could drop it) |
|---|---|---|---|---|---|
| atomic | 303,173 | 66,280 | 38,475 (12.7%) | 277 (0.1%) | 27,528 (9.1%) |
| +auto | 260,024 | 75,131 | 54,605 (21.0%) | 177 (0.1%) | 20,349 (7.8%) |

- A pure name-existence filter would remove only ~8–9% of failed Lean calls. Most "unknown" names do exist, but
  under a namespace that is not open (or with a different prefix): a **name-resolution** step (qualify against the
  export) could turn some 13–21% of failures into well-formed calls; whether they then apply is unknown.
- Implication for H2: the cheap baselines are (a) lexical filter (≤ 9% saved calls) and (b) name resolution. A
  learned applicability predictor must beat both at matched Lean calls. Implication for H1: much of the failure
  signal is "wrong namespace", which a memory could learn but resolution handles directly; H1 needs the resolution
  baseline arm too.
- Caveat: suffix matching is permissive (a short name like `foo` may match an unrelated `Bar.foo`), so "exists"
  is an upper bound and "nowhere" a lower bound on what a filter catches.

## Harness artifact: proof states lack the file's own declarations (18 Dec 2026 16:10 CET; CPU)
**Correction to the name-check section above.**

- **Symptom.** Many "Unknown identifier/constant" failures name a constant the tactic never mentions. For example, `simp` fails with "Unknown constant `logDeriv`".
  - These are 22,068 / 34,540 failed attempts (atomic / +auto), i.e. 7.3% / 13.3% of all failures.
  - In 91% / 89% of them, the constant is declared in the theorem's own file.
- **Cause (reproduced on `Mathlib/Analysis/Calculus/LogDeriv.lean`, `logDeriv_id`).** The proof states the REPL returns for `allTactics` live in an environment without the file's own earlier declarations.
  - Even `unfold logDeriv` fails with "Unknown identifier".
  - Turning off `Elab.async`, or removing `module` / `public import`, does not change this.
- **Fix (verified on that theorem).** Elaborate the file prefix up to the declaration as a REPL command, giving an environment. Then open the theorem header with `:= by sorry` in that environment.
  - In the resulting proof state, `simp` and `unfold logDeriv` make progress.
  - `simp [logDeriv_apply]` closes the goal.
- **Extent.** On the round-2 pool:
  - 7,210 / 17,619 (atomic) and 9,934 / 17,450 (+auto) searched theorems hit at least one such failure.
  - Only 0 and 1 of those theorems were solved.
  - So the harness makes roughly 40–57% of Mathlib theorems nearly unprovable whenever the proof needs same-file definitions or lemmas.
- **Effect on frozen results.**
  - P2 arms (v1, C, EI) share the harness and the theorem set, so the P2 comparisons stay valid.
  - Absolute Mathlib solve rates (all of M4/P2) are lower bounds for "provable with the full environment".
  - Verification compiles the whole file, so there are no false positives.
  - miniF2F (track B) is unaffected: its statements are standalone.
- **Corrected name-check table** (share of all failed attempts):

| track | phantom (harness) | named, exact name exists | named, exists under a namespace | named, in goal | named, nowhere (lexical filter) |
|---|---|---|---|---|---|
| atomic | 7.3% | 2.3% | 3.2% | 0.1% | 9.0% |
| +auto | 13.3% | 5.0% | 2.9% | 0.1% | 7.6% |

- **Consequences.**
  - Name resolution has at most ~3% headroom, not the 13–21% reported above.
  - "Exact name exists" (2–5%) is probably mostly the same artifact: same-file lemmas named directly.
  - **H2 is weakened further.** Cheap checks catch ≤ ~12% of failed calls. A learned applicability filter must find its savings in semantic failures, which are the large majority.
  - **Harness v2 (prefix-environment states)** is a prerequisite for any new Mathlib-split evaluation (track C), but not for frozen results. Plan: implement it as an opt-in `states: "prefix"` spec option, then measure portfolio solve rate on dev with v1 vs v2 states (CPU).

### Harness v2 pilot result (18 Dec 2026 17:13 CET; CPU; scripts/harness_v2_pilot.sh)
Setup: portfolio+grind, frozen M4 settings, the fixed 710 searchable dev theorems; arms differ only in where start states come from.

| start states | verified | gained | lost | prefix state built |
|---|---|---|---|---|
| v1 (allTactics) | 18 (2.5%) | – | – | – |
| v2 (file prefix) | **79 (11.1%)** | 61 | 0 | 687 / 710 |

- **No new false positives.** The one solved-but-unverified case, Countable.lean:135, a `calc` step, is the same in both arms.
- **Speed.** Search speed is unchanged: 0.95 vs 1.01 expansions per second.
- **What the gains are.** First tactics: aesop 29, simp 10, rfl 8, grind 7, exact? 6. These are one-liners that need same-file definitions and lemmas, which human proofs may use too.
- **Verdict.** Harness v1 under-measured Mathlib provability by about 4× for this baseline. **Harness v2 becomes the default for every new Mathlib-split experiment.** The P2 locked test stays as frozen. A v2 re-evaluation of the six frozen P2 policies on dev is queued after Goedel (scripts/hv2_dev_chain.sh).

## H2 offline pilot: can a cheap pre-filter skip failing Lean calls? (18 Dec 2026 18:15 CET; CPU; scripts/h2_offline.py)
**Setup.**
- **Data:** P2 round-2 attempt records, with the harness-v1 phantom failures removed (atomic 313k records, +auto 251k; about 10% applicable).
- **Split:** held-out by file, 80/20.
- **Metric:** share of *failing* calls skipped, at a threshold that keeps 95% or 99% of the applicable tactics.

| filter | atomic AUC | atomic skip @95 | atomic skip @99 | +auto AUC | +auto skip @95 | +auto skip @99 |
|---|---|---|---|---|---|---|
| lexical (term arguments naming no known/local name) | – | 30% at recall 99.8% | – | – | 23% at recall 99.7% | – |
| policy log-probability (free) | 0.858 | 59% | 43% | 0.854 | 57% | 35% |
| learned (linear, hashed tactic/goal features + logp) | **0.934** | **71%** | **52%** | **0.934** | **71%** | **45%** |

**Reading.**
- A linear model already beats the policy's own log-probability by about 12 points of skipped failures at 95% recall.
- A conservative lexical filter alone skips 23–30% of failures at almost no recall cost. That is more than the error-message estimate above, because it also catches misnamed hypotheses.
- So the cheap baselines are strong, and H2's learned arm must beat **logp + lexical combined**, not either one alone.

**Caveats.**
1. "Applicable" is not "useful". Losing 5% of applicable tactics may cost proofs, so only an online search at matched wall-clock decides this.
2. Lean time per call is not uniform: failing `aesop`/`grind` calls hit the 10 s timeout. Savings must be weighted by time, which the current records do not carry.
3. The records come from v1 policies and v1 states, so the v2 failure data must be regenerated before any online claim.
4. Near-duplicate (goal, tactic) pairs across nodes may inflate the scores somewhat. Files are disjoint across the split, but theorems within a file are not.

**Novelty.** This is a 3D-Prover-style filter (established). The H2 contribution would only be allocation of the saved calls across mechanisms at matched compute. Next step: add per-call Lean time to the harness logs (cheap), then run an online pilot on dev with v2 states.
