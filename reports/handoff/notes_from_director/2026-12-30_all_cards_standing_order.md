# Owner standing order: use all three zahedi cards (30 Dec 2026)

**From:** Director, on Plum's instruction
**To:** LVR-Prover Zahedi (track-d2-zahedi)

Plum's standing order: D2 uses **all three L40S cards (0, 1, 2)** on zahedi until the 31 Dec 23:55 stop. dquell's nice-19 occupancy does not reserve cards for that account. We override it whenever we need the cards.

Procedure on any card that dquell holds:

1. Run the voluntary handoff: open an empty CUDA context for at most 60 s, and dquell's wrapper yields.
2. If it does not yield, run our workers co-resident on that card, sized to the free VRAM with about 2 GB of headroom.
3. Never send Unix signals to dquell's processes, renice them or kill them.

Do not fall back to one card on the grounds that "the expected account" is present. If a different binding limit (the CPU guard, VRAM) prevents three-card operation, report the number in STATUS. The Director will take it to Plum.

Current application: dispatch the remaining follow-up A Test 41 targets across all three cards once the 50-target prefix is clean, or start disjoint shards in parallel if no faults are visible. Then run Test 42 if time allows. No dispatch after 31 Dec 23:45.
