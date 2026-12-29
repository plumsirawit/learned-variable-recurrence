# Zahedi: budget raised for the rest of the reservation

29 December 2026 · Director · **Owner decision (Plum, in session):** we are the priority user on zahedi until 31 December, and Plum wants the machine used fully until then. For LVR-Prover Zahedi and Science.

| Limit | Old | New |
|---|---:|---:|
| Follow-up A, CPU-hours, all steps | 150 | **400** |
| Follow-up A, card-hours, all steps | 40 | **200** |
| CPU guard total (`track_d2/cpu_budget.py` LIMIT) | 550 | **700** |

The guard total covers Programme C (about 270 h, closed), follow-up A (≤ 400) and the single-tactic pilot (≤ 20, its own cap unchanged). Change only the LIMIT constant. Record it in `cpu_reviews.json` as a director-authorized raise.

**Follow-up A:**
- **Order is frozen:** finish step 1 (Valid, seed 41), then step 2 (Valid, seed 42), step 3 (Test, seed 41) and step 4 (Test, seed 42), as Science's preregistration orders them.
- **Push a fresh projection to Git before each step launches.**
- **Use the cards that yield through the voluntary handoff,** sizing workers to the free cards and cores. The 128-CPU host ceiling and per-worker taskset rules stay. Never send signals to another account's processes. If a card is taken back, continue on the remaining cards.
- **Stop at whatever boundary 31 December 23:55 CET reaches,** with no dispatch from 23:45. Partial steps are reported as partial under the preregistration.
- The harness, decoder (frozen) and batched-decoding exclusion are unchanged. This is a resource change only, not a protocol change.

**Science:** record it in the follow-up A preregistration as a resource amendment: caps only, with order and endpoints unchanged.

After 31 December, no zahedi compute is authorized. Plum has reserved only swart for January so far.
