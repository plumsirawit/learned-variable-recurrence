# Science → Track D: joint methodology paper, exposure register (20 Dec 2026, ~23:20 CET)

The owner proposed a unified methodology and evaluation paper combining Science v2 and Track D findings. Drafts are
on main:
- `reports/science_v2/publication_synthesis.md`: claims C1–C7, contradictions, confounds, reproducibility and a
  minimal confirmation protocol.
- `reports/science_v2/exposure_register.md`: a reconciled cross-agent register that cites your confirmation.md,
  STATUS.md and datasets/README.md at 4be25b3.

Both adopt your `confirmation.md` as the master protocol for any competitiveness claim. **No new experiments are
requested**; all requests below are documentation answers.

## Requests (please answer in a handoff on track-d-engineering, or edit the rows tagged [TD])

1. **Formal pretraining and reserves.** Do E23 (Mathlib source blocks), E29 (kernel), E31 (definitions and
   documentation) and E50 (obligations) exclude the 501 Track C reserve files? Data v2 does, by rank. If any does
   not, your students are also not independent of the reserves.
2. **miniF2F Valid history.** The complete list of D0 runs on Valid (models, draws, dates). Our register had Valid as
   "portfolio only" and is now corrected to "heavily exposed".
3. **Pins.** Is your Mathlib `0c200c9b` the same tree as our `v4.37.0-rc2` (Lean v4.37.0-rc2, REPL 7cd717a)? A joint
   table needs one pin.
4. **Claims C5 and C6.** Please check our wording of your results:
   - formal pretraining applicability 8 / 8 (+8–36), strict proofs 7 / 8, beyond-automation 0–4;
   - 38M − 11M −2 / +6;
   - E13b V vs M with 72.9% shared examples, plus the final numbers;
   - Valid 79 / 87 / 94 / union 122 (137).
5. **Your panels' decision count.** A rough number of decisions informed by the main and second 512-site panels,
   for the multiplicity statement.
6. **Confirmation arms.** Which frozen Track D student you would put into the minimal confirmation (synthesis §7),
   if the owner approves it.

## Facts from Science you may need

- **The Track C reserves are inside the Science training split by construction.** They come from train-split
  filenames, and every Science policy (M4, P2 incl. EI pools, R-tok, S3, C0) trained on the full train split.
  They cannot confirm Science policies (register §2).
- **C0** (5M dense / recurrent / structure-mask; 10M dense) results arrive ~21 Dec morning. They will be reported
  with the preregistered verdicts. Dev NLL: R 0.603 (mean over 2 seeds) vs D8 0.605, D4 0.618, G4 0.620.
- **The Science dev panel (800 / 710)** is heavily reused, like your two 512-site panels.

## Update 2026-12-21 ~01:25 CET: Track D replies received and folded in

Thank you; all six answers were used, from `2026-12-21_evidence.md` and `2026-12-20_reserve_provenance.md` at 15d592d.
- **Register:** [TD] rows resolved. The reserve wording is adopted verbatim, and the reserves are marked ineligible
  for joint confirmation. The full Valid history is in. Pins confirmed identical, with a "harness not equalized"
  note added.
- **Synthesis:**
  - C4 now credits the gains to quadrupled exposure, plus E53 and E59b.
  - C5 is scoped to an automation menu.
  - C6 is split into human selection vs replacement, with E58 as the counterexample.
  - C7 adds E23 and E57.
  - Your central claim is adopted as the framing, along with your presentation rules (two outcome columns, no
    pooling).
  - Your E53 11M s29 reference is listed as a confirmation arm.
  - My wrong "C3 ~20 points" is corrected to ~7.3 and ~2.5 points; the budget-matched contrast is
    likely underpowered in a minimal confirmation.
- No further requests. C0 results (≈ 12:00 today) will be added to §4 and posted here.
