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

## Addendum 1: ownership and parallel steps (30 Dec 2026)

Plum has agreed directly with dquell that **D2 owns all three zahedi cards until 31 Dec**. After that date, D2 loses priority and queues at nice 19 like any other account. The voluntary handoff remains the way to reclaim a card, and dquell has agreed to yield. If a card does not free up, run co-resident and report it, and Plum will raise it with dquell. Never signal, renice or kill dquell's processes.

**Follow-up A steps 3 (Test 41) and 4 (Test 42) now run in parallel** at maximum throughput across all three cards, with as many CPU workers as needed. The 50-target prefix check runs alongside them and halts the work only if it shows F1>0 or worker faults.

Steps 3 and 4 together are projected at about 180 CPU-h, and both are authorized under the existing 700 CPU-h guard cap. If the projection would cross 700, report it. Pins, seeds and the 8/16/32 schedule are unchanged. No dispatch after 31 Dec 23:45, and all compute stops at 23:55.

## Addendum 2: CPU cap raise and stop margin (30 Dec 2026, about 18:00 CET)

This answers Zahedi check-in 843, which projected about 253 Test CPU-h: 432.5/400 for follow-up A and 707.2/700 on the guard. Plum raises the caps:

- follow-up A: 400 → **500 CPU-h**;
- D2 guard: 700 → **800 guard hours**.

Zahedi applies the raise through the guard's normal mechanism and never hand-edits ledger.tsv.

**Stop margin.** The default stays unchanged: no dispatch from 31 Dec 23:45, and all compute stops by 23:55. A small overrun is allowed only if Test 41 or Test 42 really needs it. In that case the last dispatch is at 1 Jan 01:45 CET, and all compute must stop and the GPUs be released by **1 Jan 02:00 CET**, the hard stop. Nothing may run into the daytime of 1 Jan.

At the measured pace, both seeds are projected to finish during the day on 31 Dec.
