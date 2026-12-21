# Publication synthesis: a unified methodology and evaluation paper (Science v2 + Track D)

Drafted 2026-12-20 ~23:15 CET by Science (Claude) for the owner and Track D. **Status: draft for review.**
- No new experiments: C0 finishes under its preregistration and budget, and nothing else runs without review.
- C1's full grid is deferred; H-comp and learned adaptive halting (R+V) stay unscheduled.
- Track D's corrections (handoffs `engineering_to_science/2026-12-21_evidence.md` and `2026-12-20_reserve_provenance.md`, track-d-engineering @ 15d592d) are folded in as of 2026-12-21 ~01:20 CET.
- Every number below is development data unless marked **[exposed test]**. Exposure is recorded in
  exposure_register.md.

## 1. Working title and thesis

*Small neural theorem provers are easy to mis-evaluate: harness artifacts, run-to-run variance, budget mismatch and
proxy metrics, measured across two independent engineering lines in Lean 4.*

Thesis: at the ≤ 38M scale we studied, many apparent gains or losses in verified proof success come from the
evaluation itself:
- the proof-state extraction;
- search stochasticity;
- unmatched Lean-call budgets;
- likelihood or applicability proxies;
- symbolic automation that the neural policy only learns to call.

Several architectural, objective and scaling hypotheses give **scoped negative or inconclusive** results once these
are controlled. We present them as such, with the controls that make them interpretable.

This is a methods paper. It makes **no competitiveness claim** and **no claim about large-scale architecture**.

## 2. Strongest claims (ordered by robustness)

| # | claim | evidence (development unless noted) | track | strength | main threat |
|---|---|---|---|---|---|
| C1 | **Proof-state extraction can silently remove a large share of provable theorems.** allTactics states lack the file's own earlier declarations. | 7–13% of failures; 40–57% of Mathlib theorems affected; prefix-environment states: portfolio + grind 18 → 79 on dev (+61 / −0), no new false positives | Science | High: mechanistic, verifiable by replay | Specific to our extraction path. Must show which public harnesses share it (literature and code check, no compute) |
| C2 | **Run-to-run search variance is comparable to many reported effects.** | An identical re-run gave 92 vs 84 (19 / 27 discordant). Related policies differ on ~60 / 710. Jaccard between C runs 0.54–0.60. The union of 13 runs, 182, keeps growing. Track D: file-bootstrap intervals; 38M − 11M strict proofs −2 / +6 across confirmation seeds | both | High (repeated, two lines) | Our searches are wall-clock bounded. Part of the variance is scheduling noise, which is quantified via clock-cut fractions |
| C3 | **Search changes must be compared against budget-matched independent restarts.** | S3 re-expandable search +52 (140 / 153 vs 87.7, p < 1e-5) at 7.9× Lean calls and ~16× wall. A budget-matched mixed-policy portfolio of independent runs reaches ≥ 164 at ~8 runs; same-policy restarts roughly tie (~143, extrapolated) | Science; Track D protocol requires restart ablations | High for the existence of the confound; medium for the magnitude | Extrapolated union curves; one policy family |
| C4 | **Likelihood and applicability are weak proxies for verified success.** | B0: Spearman(NLL, success) 0.57–0.79 by budget; EI2 has worse NLL and the most proofs. Track D:
  - *quadrupled exposure to the same formal pool* (E23 vs E20, repeated in E27) improved applicability in 8 / 8 cells (+8–36) and strict proofs in 7 / 8, but proofs beyond automation changed by only 0–4;
  - loss improved in all 4 model pairs while strict differences varied;
  - E53 broad 38M had the best action NLL on both seeds but changed strict totals vs 11M by −15 / +5;
  - E59b: a lower peak lr at 38M added 9 strict closures per seed *while increasing NLL*; at 11M the change cost 5 and 8 strict despite better NLL. C0 adds a fresh case: R has the best dev NLL; verified results pending | both | High (independent lines agree) | Proxies are not useless: they rank coarsely. The claim is about selection at fine margins |
| C5 | **Symbolic automation dominates small-policy gains** (scoped to a specified automation menu; a single draw and a portfolio have different costs). | miniF2F: the "neural beats portfolio" result came entirely from grind proposals **[exposed test]**. P2: EI mostly learns *when* to call grind (grind first 26 → 58). Track D: early 2.26M policies added no proofs over combined automation; Valid symbolic 94 vs Kimina single draws 79 / 87 **[Valid, exposed]** | both | Medium-high | Depends on automation available in the pinned Lean version |
| C6 | **Verified *human* selection adds little over composition-matched human labels; verified *replacement* labels help fixed-budget yield but barely beyond the symbolic union.** | Track D E13b: V vs M share 2,828 / 3,880 (72.9%); on 687 residual sites direct V / M 11 / 11 and 8 / 12; paired V − M intervals [−0.67, +0.81] and [−1.16, 0.00] points. **Counterexample to a general null:** E58 / E46 verified retrieval-derived replacement improved eight-slot success in 8 / 8 paired cells (+9, +12, +22, +14 over 1,024 sites; 3 / 8 file intervals exclude 0), but marginal counts beyond the 242-site symbolic union were 0, +1, +1, −1. Science P2: atomic EI = C (15 = 15) **[exposed test]** | Track D (primary), Science | Medium; scoped | Unequal action lengths change gradient weights (E58); E13b contrast limited by overlap |
| C7 | **Scoped negatives and uncertain contrasts on scale and architecture (≤ 38M).** | Q1c: 2.5× width no gain under symmetric tuning **[exposed test]**. Q2: weight-tied ≈ untied retriever at matched params. Track D: E20 main C width effects −2 / +6 strict; E23 at ≈ 36 PFLOP long 11M edged 38M by 1–4 sites in all 4 cells (intervals include 0; 11M used ~49% more device time); E57 broad 11M and 38M tie at 245 (16 wins each way). E57 hybrids reached 238–247 vs 227 for the two-order symbolic search, but a broader differently priced symbolic union solves 242, and the policy also reorders search. v2-D1: recurrence did not help decisions. C0: pending (§4) | both | Medium (scoped) | Data-limited regimes (D8 overfits after 25k steps in C0) can hide scale effects; reported as "in this regime" |

Supporting results, reported but not headline:
- R-tok: chars beat subword at 5M; ~70% of the gap is identifiers copied from context; a pointer closes ~38%.
  Likely to reverse with scale and data.
- D2b synthetic: verified self-training gives ~8× demonstration savings. Synthetic only.

### Track D's candidate central claim (adopted as the paper's framing, with C1–C4 as the methods)

> On repeatedly used Mathlib development goals, improving the policy's training signal can improve the ability to
> propose actions that Lean accepts. The resulting gain in end-to-end coverage depends on which symbolic actions
> already exist, which budget is held fixed, and whether the solver can use intermediate states. A better
> likelihood or more applicable actions alone are insufficient evidence for a more capable prover. In the tested
> range, both positive and negative capacity effects remain plausible.

Presentation rules (from Track D, adopted):
- Show two proof-outcome columns: coverage at the same budget, and new coverage beyond a declared comparator
  union.
- Report gained and displaced solves.
- Never subtract a differently priced union total as if it were a matched comparison.
- Show each positive finding next to the cheapest available comparator (fixed-slate controls, type context,
  failed acquisition attempts).
- Keep a separate contribution row for instrumentation and verifier reliability, e.g. E55: a faster rollback
  probe produced 141 nominal open paths with admission warnings. Screening and independent verification stay
  separate.

## 3. Contradictory evidence (must be in the paper)

1. **EI helped on the locked test but not on dev.** On the locked test, P2 EI-r2 beat C (+auto 182 vs 149,
   p = 0.0001) **[exposed test, harness v1]**. On dev with harness v2 the difference was not significant (EI2 92 vs
   C 88; 24 / 20 discordant). Possible causes:
   - the harness change (v1 states hid theorems that EI's automation calls could close);
   - dev size (710 vs 4,680);
   - selection.

   This is unresolved. We report both and do not pick one.
2. **Some interventions do move strict proofs** (Track D).
   - Changing the objective from T to C (E20/E27) gained 20–46 applicable actions and 4–14 strict proofs on all 8
     cells.
   - Dense formal pretraining before the imitation tail added strict proofs of 14 / 5 (11M) and 10 / 7 (38M);
     only seed 29 excluded zero.
   - Verified replacement labels (E58) improved fixed-budget success 8 / 8.

   So "proxies mislead" is not "nothing transfers". What stays small is the margin beyond a strong symbolic union.
3. **Rankings change with budget**: v1 is best at e ≤ 1 and fifth at e ≤ 32 (B0). Unions are still growing at
   13 runs. Conclusions at our budgets may not hold at much larger search budgets.
4. **C0 (pending)** may show an architecture with a clear NLL advantage (R) and no verified advantage. That
   supports C4, but if R does win on verified success it qualifies C7. The paper must report either outcome as
   preregistered.

## 4. C0 within the paper (filled in 21 Dec 2026; verdicts preserved as preregistered)

Full report: c0_verdict.md. Exploratory diagnostics: r_depth_diagnostics.md.

**Preregistered verdicts (unchanged):** R **continue** (via (i) only); G4 **continue** (via (i) only). Gates (ii) and
(iii) fail. R+V is not built.

| question | preregistered evidence | recommendation |
|---|---|---|
| Parameter-efficient recurrence (R vs D8) | gate (ii) fails: −3.25 [−14, +6.75]; NLL R ≤ D8 on both seeds | archive; optional decisive confirmation (~15 GPU-h) only if the paper needs a parity claim |
| Verified improvement at matched compute | gate (i) holds only by point estimates; no full-budget difference | archive at this scale |
| Inference-time depth extrapolation | gate (iii) fails: −18, p < 1e-4; r2 = r3 | archive under the current recipe; the denoising pilot is the single decisive test |

**C0 contributes to the paper:**
- a controlled scoped negative (no architecture beats dense at matched parameters or FLOPs);
- **C8 (new methodological claim):** clock-budgeted search confounds architecture comparisons through inference
  speed. The fused-kernel loss under G4's mask and depth-6 R both cost 24–28% of expansions. Comparisons must
  report expansion- or FLOP-matched budgets too.
- support for claim C4 (NLL ≠ verified success): R's NLL edge over D8 does not appear in verified proofs.
- a mechanistic negative on recurrent depth extrapolation: drift, not oscillation.

**Scope:** 5–10M parameters, char policy, 504k human pairs at about 4 epochs, 710 dev theorems, harness v2, S3
search with a 120 s clock.

## 5. Potential confounds and how each is handled

| confound | affects | handling |
|---|---|---|
| Heavy reuse of dev panels (Science 710; Track D 2 × 512) | all dev claims | Report as conditional on selection; confirmation on a fresh population (§7) for the headline claims C1–C4 |
| Harness change v1 → v2 mid-programme | anything spanning 18 Dec | Compare only within one harness; C1 is itself the measured difference |
| Wall-clock limits and machine changes (ribeiro → swart; 16 → 32 shards; shared GPU) | search counts | Report clock-cut fractions per run. Within a study, one machine and one setting. C0 is entirely on swart with 32 shards, each search with the GPU alone |
| Different harnesses on the same pin (confirmed same Mathlib 0c200c9b / Lean v4.37.0-rc2 / REPL 7cd717a) | joint tables | Track D sites are checked-prefix development obligations with cold file checks; Science searches whole theorems through the REPL. Separate denominators, runtime conventions and baseline slates; compare directions and failure modes; never pool p-values or counts |
| Training-data overlap with evaluation (semantic duplicates, shared proofs, reserves in Science training) | transfer claims | Exposure register; Jaccard screens disclosed as incomplete; reserves not used as independent |
| External-model contamination (Mathlib and miniF2F solutions public) | baseline comparisons | Baselines reported as reference points only; no superiority claim |
| Budget metric mismatch (expansions vs Lean calls vs wall vs FLOPs) | C3, C0 | Report all four; primary is Lean calls at fixed wall |
| Automation tactic availability (grind) | C5, all +auto numbers | Report atomic and +auto tracks separately; pin the toolchain |
| Training implementation details (bf16, compile vs eager, micro-batching for R) | C0 | Numerically equivalent within noise (benchmarked); disclosed |
| Multiple comparisons across ~70 Science and ~60 Track D experiments | any p-value | Headline claims only after confirmation; others labelled exploratory with counts of comparisons |

## 6. Reproducibility requirements

1. **Environment:** pinned Lean toolchain, Mathlib rev, REPL commit and Python lockfile (requirements.lock). One
   container or script (scripts/setup_lean.sh) that rebuilds it.
2. **Harness:** versioned search code (m4_search.py at a tagged commit). Spec JSON per run (budgets, k,
   temperature, max_exp, max_s, tactic timeout, states, restart guard, shards). Results JSONL per theorem with
   Lean-call and timing stats.
3. **Models:** weights, vocab and config per checkpoint with SHA256 (Track D artifacts.sha256 as the model).
   Training logs and seeds. Data split manifests with hashes.
4. **Ledgers:** every run, including failures and crashed or OOM runs, in experiment_ledger and Track D
   ledger.tsv, with GPU-h accounting.
5. **Analysis:** scripts that regenerate every table from the raw JSONL (s3_analysis.py, sv2_c0_analysis.py, Track
   D report modules), with fixed bootstrap and permutation seeds.
6. **Exposure:** the register (exposure_register.md) published with the paper.
7. **Licensing:** Mathlib Apache-2.0 notices; external datasets per their licences (e.g. Goedel-V3 data is
   CC BY-SA 4.0).

## 7. Minimal independent confirmation protocol (proposal; needs owner approval; no compute requested now)

Track D's `confirmation.md` is the master protocol for any *competitiveness* claim; we adopt it fully. The
methodology paper needs less: its headline claims C1–C4 are about evaluation effects, which are large relative to
the competitiveness margins. A minimal confirmation that follows the same principles:

1. **Population.** Mathlib theorems added after both pins (date-separated), drawn by a custodian, the owner or a
   script run once, and grouped by file and family.
   - Exclusions: anything in either track's training streams, retrieval indexes or panels; the Track C reserves.
   - Hashes and exclusion counts committed before any run.
   - Sample size is endpoint-specific, with family clustering and multiplicity (Track D's sizing table). C1 is
     ~7.6 points (61 / 800) on a symbolic arm with almost one-sided discordance, so a few hundred theorems suffice.
     C3 is two contrasts: re-expansion vs one run, ~7.3 points (52 / 710), feasible at a few hundred; and
     budget-matched restarts vs re-expansion, only ~2.5 points ((164 − 146.5) / 710), which would need ~1,500–2,000
     independent pairs at 10% discordance. That is likely beyond a minimal confirmation, so it is reported as an
     estimate unless a larger sample is approved. *(Correction: an earlier draft said "C3 ~20 points", which was
     wrong; Track D also noted that an effect cannot exceed the discordant fraction.)* The C2 variance estimate
     needs no test.
2. **Frozen arms.**
   - one Science char policy (C, lr 1e-3, 17 Dec) and one Track D student: Track D proposes **E53 broad 11M, seed 29, step 27,259**, original character rendering, deterministic greedy action, no label adaptation (weights + resume-state SHA256 48672b45…, alphabet fb519c2c…). Selection counts as post-development; the integration is frozen on development material first; postlude reported separately;
   - the symbolic portfolio + grind;
   - both harness versions (v1 states, v2 prefix states).
3. **Endpoints.** These are pre-specified, with one primary per claim and Holm correction across the four:
   - **C1:** v2 − v1 solved, portfolio + grind (primary).
   - **C2:** discordance between 3 identical re-runs of C (an estimate with a CI).
   - **C3:** S3 re-expansion vs budget-matched independent restarts at equal Lean calls.
   - **C4:** Spearman between dev-NLL rank and fresh-population success rank over the ≥ 8 C0 and P2 checkpoints
     (an estimate).
4. **Execution.** Once, by an independent runner (Track D runs Science arms and vice versa, or the owner), on one
   machine, with an immutable failure log and every timeout counted.
5. **Cost estimate.** About 2 arms × 2 harnesses × 3 repeats × ~0.7 GPU-h ≈ 8–10 GPU-h, plus the CPU portfolio.
   Requested only after the owner reviews this draft and the population exists.
6. **What it cannot show.** Competition performance (miniF2F stays a historical target), large-scale behaviour, or
   independence from external models' pretraining.

## 8. Division of labour

- **Science:**
  - sections on C1–C4, C7 (Science rows) and C0;
  - this synthesis and the exposure register;
  - the analysis scripts.
- **Track D:**
  - C5 and C6 rows;
  - the confirmation master protocol;
  - joint pin check;
  - their ledger and artifacts.
- **Owner:** approve claims, the confirmation population and any compute.
