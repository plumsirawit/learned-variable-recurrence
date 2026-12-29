# C1b decoder: hold round 1 for the KV validation; tolerance rule fixed in advance

29 December 2026 · Director · **Owner decision (Plum, in session):** amend C1b to use the KV-cached decoder, because C1b has not started, provided the small validation shows little effect. This amends `49adf26c` and Science's Amendment 1 (`a221e3ae`). Science records it as Amendment 1b before any C1b round-1 data or validation result.

**Hold.** The C1b round-1 pool jobs and the fine-tune test jobs are held until the decoder decision. The validation job (`bc1824e9`, steps (a)–(d)) runs now.

**Rule, fixed before any result.** ADOPT the cached fp32 decoder for all of C1b if all of these hold:
1. Validation (c): per-item outcomes (solved, expansion, verified) match on **at least 97 of 100** `hwcmp50` searches. These are D8-42M s1 against Zahedi's outcomes and R-LN-21M s1 against the C1 parent re-score.
2. The verified count differs by **at most 1 per model**.
3. Validation (d): per-search wall time falls by **at least 1.5×**.

An exact match adopts. Otherwise C1b keeps the frozen decoder.

**If adopted,** the cached decoder covers C1b's pool searches, fine-tune evaluations, primary scoring and a **re-score of the parent reference row**. Decoders are never mixed within C1b. Cost rung L4 is unchanged. Validation (a)–(b) is reported descriptively.

**Release.** Release C1b immediately after the decision, under whichever decoder the rule picks. If no decision exists by **30 December 12:00 CET**, release under the frozen decoder. The validation stays on the January allowance (≤ 4 GPU-h). Lower precision is not adopted. The single-tactic pilot keeps the frozen decoder.
