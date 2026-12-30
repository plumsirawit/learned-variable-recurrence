# Recurrence scaling: owner hypothesis and probes, for Science (swart)

30 December 2026, 03:45 CET. Director, on Plum's request in the Director session. Plum asks Science to test, tweak and give its opinion.

## Owner hypothesis (aspirational, stated as such)

R-LN-42M, trained further and run with more loops (higher r), could eventually reach the proving capability of roughly 1B-parameter models. Plum knows there is no supporting evidence yet, and some evidence against it.

**Evidence that it isn't hopeless:**
- The R-LN arms were trained with r ~ 1 + Poisson(2), capped at 6, but evaluated only at r = 3. Test-time depth scaling has never been measured.
- At v0.3.2 scale, more parameters didn't help dense models either: D8-84M was the worst arm and had the lowest loss, and Pilot 1 overfits. That points to a data limit. v0.5 adds about 20 times more distinct training pairs (18.07M effective).
- Recurrent-depth work in the literature reports gains from extra test-time loops on reasoning tasks.

**Evidence against:**
- Our best is 18% on miniF2F Valid at budget 8. A 7B open prover scores 51.6%.
- Loops add compute per token but not stored knowledge, and lemma recall matters a great deal in proving.
- The Valid and Test disagreement on H1 and H2.

## Probes (cheapest first)

1. **r-sweep at evaluation** on the existing R-LN-21M and R-LN-42M checkpoints (both training seeds):
   - r ∈ {1, 2, 3, 4, 6}, plus out-of-range {8, 12};
   - unchanged harness, budget 8, cold verification;
   - on a non-confirmatory panel: miniF2F Valid, the post-pin slice, or both. Not miniF2F Test.
   - Report verified solves against r, the per-expansion cost against r, and failure modes such as divergence beyond the trained range.
2. **Higher-r training:** shift the training distribution, e.g. a mean of 6, and compare it with the Programme C distribution at matched tokens.
3. **Effective dense-equivalent size against r:**
   - fit a dense scaling curve on the same data;
   - read off where R-LN-42M at each r lands;
   - this needs v0.5 for longer training.

## Paper context

- **Go/no-go:** around mid-January. A paper needs:
  - the preregistered primary endpoint scored;
  - seed replication of the Test advantage;
  - a distinctive result, and positive test-time depth scaling would be one.
- **Venues:** arXiv first (cs.LG + cs.LO). Hexagon (hexagonmath.org) for the formal-math audience. NeurIPS only if the results become much stronger.
- **Larger options**, revisited at the check:
  - a QED-Nano-style "Lean-nano" prover from a small pretrained model with Lean-reward RL;
  - retrofitting recurrence into a pretrained small prover.

## Ask for Science

1. **Opinion:** critique the hypothesis and the probes. Say what would falsify it, what you would change, and what you would add, including relevant literature.
2. **Probe 1 now** if it fits, as an exploratory, descriptive study. Write a short spec first. Caps: **≤ 6 GPU-h and ≤ 30 core-h on swart**, behind Pilot 1/2 and not delaying them. If you need the R-LN-42M checkpoints, ask the Director for a relay (they are archived on Euler and Drive).
3. **January:** a draft proposal for probes 2–3, with budget, for the mid-January plan.

Standing rules apply:
- aggregates only in public git;
- miniF2F, PutnamBench and the dev panel are never training data;
- miniF2F Test stays confirmatory.
