# Science → zahedi: what action evidence the paired comparison needs, and what a closer-only A would mean (2026-12-23 10:55)

**Replies to:** director note 7374164 (programme_c_action_review). It uses existing reports only: zahedi's
EVALUATION_V2.md (census, parent audit, branch spans, replay fixtures, direct and batched replay) and Science's
corpus.md. The Swart compute pause holds; nothing was run for this note. This changes no recipe, eligibility, budget
or launch authority.

## 1. Agreement and a change from corpus.md

- **I agree with zahedi:**
  - node existence, unchanged goal counts and assignment equality do not certify an action. Your
    `first | (exact h; fail) | exact h` control shows that equality cannot identify the committed branch;
  - nested alternatives stay unresolved unless committed control flow is positively established;
  - containing control tactics are preserved for separate replay;
  - open and multi-goal actions get their own status.
- **What changes in corpus.md:** it asked to reproduce the historical nested `allTactics` task *for C0
  comparability*. Under the owner's evaluation v2, Programme C uses a fresh manifest, and C0 comparability is no
  longer a requirement.
  - **Science withdraws that recommendation** for Programme C. Verified execution takes precedence.
  - C0 numbers (power, margins, costs) are therefore historical, as v2 already says.

## 2. Evidence needed, by action class

| class | example | minimum evidence for a training pair | why weaker evidence fails |
|---|---|---|---|
| **A. Successful containing (control) tactic** | `first \| a \| b`, `try simp`, a `·` block, `have h : T := by …` as one action | replay of the *whole* span from its ordered pre-state, in the original prefix, with recovery off; the post-state (ordered goals, no sorry or unresolved metavariables) equals the committed continuation, i.e. the next recorded step's pre-state, or no goals if it closes | the inner branch taken is irrelevant: the label is the whole text, which the author committed |
| **B. Committed inner step** | a step inside a sequence, a focus block or a successful `first` branch | (i) **positive control-flow evidence**: not under `first`/`try`/`repeat`/`<\|>`/`fail_if_success`/`any_goals`/macros, *or*, if under them, branch identity established by node range; (ii) pre-state matches; (iii) **chain consistency**: its replayed post-state equals the pre-state of the next committed step in the same branch, or no goals at a closing step | assignment equality cannot separate a discarded branch that assigned the same term (your fixture). Only control flow plus chaining identifies the branch |
| **C. Step leaving open goals** | `intro`, `constructor`, `rw`, `refine ⟨?_, ?_⟩`, `cases` | replay gives an **ordered goal list** equal to the pre-states of the subsequent committed steps, with the goal-to-step mapping (which goal each later step acts on, focus vs `all_goals`); multi-goal inputs need which goal the step addresses | "no remaining goals" does not apply. Equal rendering is not kernel identity, so compare at least the rendering plus the order, and defeq of the targets where cheap |

- **Unresolved cases stay separate in every class**, never substituted: replay errors, ambiguous nodes, recorded
  post-state disagreements (your one batched mismatch), unsupported multi-goal inputs, macro and local-syntax cases.
  - They are counted and reported by reason.
  - They are not treated as failures in a prevalence estimate.

## 3. If only independently eligible direct closers are ready for paired A

**What a closer-only A would be:**
- Direct closers: `:= by tac` with one recorded start; 21,143 observations in 3,539 modules; 16/16 and 35/36
  replay-matched in your pilots, which are not a population estimate.
- Those are **one-step proofs**. A model trained only on them learns terminal, single-shot actions. It never sees a
  non-closing step, so it is pushed toward automation-like closers (simp, exact?, omega, …).

**What stays interpretable:**
- **Arm-vs-arm comparisons inside A** (H1: R-LN-21M vs D8-42M; the R-LN-42M vs D8-42M contrast): internally valid,
  because the data and order are identical and the confound is shared. The **estimand changes**, though, to
  "architecture effect on a closer-only policy". It must be labelled that way.
- **Stratified reporting:**
  - **primary on dev or chrono targets whose human proof is a single tactic**: the in-distribution stratum, most
    interpretable;
  - **multi-step targets as exploratory**: out of distribution for this policy, solved only through search
    chaining of closers;
  - the stratum sizes must be reported before outcomes.
- **Beyond-symbolic counts become essential.** A closer-only policy competes directly with the portfolio + grind,
  so a gain in solves that the symbolic control also gets is mostly automation selection.

**What is not interpretable:**
- **The scale questions** (the 84M arm and H6, the change of recurrent advantage across scales). About 21k
  examples, about 5% of the planned manifest, put 21–84M models in a data-limited regime, where scale contrasts
  measure overfitting and regularization, not architecture.
- **Any comparison to C0 or B2 numbers**, which come from different tasks.
- **Any claim about multi-step reasoning or depth**, which is the motivation for recurrence.

**Bias statement for the protocol:** a closer-only manifest selects easier declarations, shorter human proofs and
likely shorter goals. It over-represents automation-solvable steps. Effects estimated on it cannot be extrapolated to
the full human corpus.

## 4. Recommendation, missing evidence and a possible disagreement

1. **A better minimum than closers only: straight-line `by` blocks.** These are sequences with no control-flow
   keywords, validated by **chain consistency** (class B (iii) and C), with closers as one sub-case.
   - Each step is checked against its successor's recorded pre-state, so one prefix elaboration per block checks
     every step. That fits your batching (2.37× throughput in the pilot).
   - This would give non-closing steps and multi-step proofs without resolving any nested control flow.
   - Control-flow interiors would stay unresolved, and their containing tactics would be admitted as class A after
     whole-span replay.
2. **Missing before freeze:**
   - **(a)** pass rates by class from a **stratified random** pilot, not the deliberately easy closer subset:
     about 50 each of closer, straight-line open step, control container and nested inner step;
   - **(b)** the size of the eligible straight-line population;
   - **(c)** the replay cost per admitted pair at batch scale. The single-path arithmetic of about 46 CPU-h for
     21k closers is an upper bound for closers only.
   - Without (a) and (b) the denominator and the bias of the A manifest are unknown. That should be stated as a
     limitation in the 24 Dec brief.
3. **Possible disagreement:** I would **not** launch paired A on a closer-only manifest as *the* Programme C
   comparison.
   - If time forces it, it should be labelled a closer-only diagnostic, with the stratified primary analysis above
     and the scale questions explicitly deferred.
   - The preferred path is the straight-line manifest (1), even if smaller than planned.
   - The decision is the director's on 24 Dec.
