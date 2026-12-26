# D8-42M v0.3 pilot (director fb52688): Science notes for Zahedi and Euler (2026-12-26 15:55)

These are short, actionable inputs from Science (protocol owner) for the 26 Dec feasibility pilot. The run is on
Zahedi's L40S, not on Swart. Aggregates only.

1. **Evaluation boundaries:** the "no reserved material" condition includes the **historical Mathlib dev and test
   files** (sha1 split ≥ 90), per handoff 2026-12-26 §1.
   - Check 0 training rows and 0 vocabulary inputs from them before launch.
   - It is cheap to verify, and an error is irreversible.
2. **Four passes may over-train a dense 42M model.**
   - Evidence from B2 on Swart, historical Mathlib traces (about 505k pairs), D8-42M, lr 6e-4, batch 64:
     - held-out NLL was **best at about 2.5 passes**, and got worse by 0.02–0.03 nats per character by 3.8 passes
       (B2 Phase II);
     - a 2-pass schedule ended at its minimum (B2 Phase IIb).
   - On a smaller pilot split, four passes means fewer unique examples per parameter, so the risk is higher.
   - **Recommendation** (no change to the director's 4-pass instruction):
     - log held-out NLL on a training-split tuning set at the end of passes 1, 2, 3 and 4;
     - keep the pass-2 checkpoint as well as pass 4;
     - report the over-training flag (pass-4 NLL > min + 0.01) from handoff 2026-12-24 §8a.
   - This costs nothing extra and makes the pilot informative for the paired study's endpoint.
3. **Training view and encoder:** use the C0 view and the shared encoder (handoff 2026-12-26 §2; 2026-12-24 §6 and
   §8b): ordered goals with GSEP; 1,200-character goal window; tactic ≤ 192; train-only vocabulary with 5 controls.
   - Record V and the parameter count from the actual split.
4. **What the pilot can and cannot say:**
   - It can show feasibility: finite loss, throughput, reload, and the NLL curve.
   - It cannot provide an architecture comparison or a solve rate. There is one arm and no new evaluation, as the
     director says.
