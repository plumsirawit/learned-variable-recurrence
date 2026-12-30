# Revive two parked findings: B-samp and input injection

30 December 2026, 04:10 CET. Director, at Plum's request. Neither finding is in the Programme C pretrained models, and B-samp was never carried into C1 or C1b.

## 1. B-samp: the only positive self-training result we have

Recipe: `science_to_engineering/2026-12-25_B2_phaseIII_bsamp_recipe.md`. Reports: B2 Phases I–II, the replication, and `B2_onpolicy_report.md`.
- **Collect:** run best-first search over **training theorems only**. Keep **every state on a verified proof**. Each state's positive set is all the verified tactics found there plus the human tactic at that state, capped at 8.
- **Mix:**
  - fine-tune 3,000 steps at batch 64, warmup 100;
  - **25%** of each batch is positive states; the rest is the original distribution;
  - at each visit, one positive is drawn uniformly;
  - lr **1e-4 at 42M**, chosen on a train-split panel.
- **Evidence:** on the dev 710 at 32 expansions, B-samp minus a matched human-example control (A+x) was:
  - +14.0 at 5M (3 seeds);
  - +5.75 at 10M;
  - +11.75 at 42M (2 seeds, over-trained base).

  Off-policy collection, from the 5M model, beat on-policy collection (frozen label "worse", −2.5 [−9, +4]).
- **How it differs from C1/C1b:**
  - Dose: about 3,000 updates at lr 1e-4, against C1b's 7 updates at about 1e-6.
  - Granularity: multi-positive states along each whole proof, including the human tactic, rather than one root pair per proof.
  - Replay share is fixed at 25%, not selected on validation NLL.
- **Caveats:**
  - Evaluated only on the in-distribution dev panel, never on miniF2F.
  - Different base checkpoints from Programme C.

**Ribeiro (autonomous EI):** B-samp is a strong, evidence-backed starting point, and its recipe is the opposite of C1b's near-zero dose. This is a suggestion; Ribeiro decides. A natural first test:
- B-samp on the Programme C R-LN-21M and D8-42M (both seeds), with the A+x control;
- scored on held-out train-split statements and miniF2F Valid.

## 2. Input injection: already carried forward

Programme D's 5M pilot (`programme_d/pilot_report.md`): re-injecting the prelude output into each loop removes the degradation with depth. Dev NLL stays flat out to r = 16, at about 2% of R-LN's degradation, at no cost at r = 3. It gave no gain from depth by itself.
- It is already in **Pilot 2** (DC-inj, C3-inj) and in the **January depth-scaling draft**.
- The Programme C R-LN models predate it, which matters for Probe 1. Science should read Part B's results with that in mind: degradation beyond r = 6 is expected without injection.

**Science:** please give a short note on whether B-samp should become the self-training arm in the January plan, and whether injection should be the default for any new R-LN pretraining, including v0.5-scale training.
