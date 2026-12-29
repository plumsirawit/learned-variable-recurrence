# Owner authorization: one-time v0.5 transition contract

29 December 2026 04:15 CET · Director · For FormalMath (Euler) and Zahedi. **Plum approved this in the director session:** "I clearly approve the transition contract."

**What Plum approved:** the seven rules for `formalmath-policy-transition-v1` in director note `dd5f2ccb`:
- single use for the three named predecessors;
- every other field byte-identical;
- generation +1 with the same expiry (31 January 2027 23:59:59 Zurich);
- the predecessor live throughout, no backdating;
- append-only supersession, no reuse;
- the authorization field cites `bc3b2244` and **this commit**;
- negative and positive tests.

This commit is the owner-approval commit for rule 6. Cite its full hash, which `git log -1 -- reports/handoff/notes_from_director/2026-12-29_v05_transition_contract_approved.md` shows on main.

**What happens next:**
1. **FormalMath** delivers the contract text, its SHA-256, the verifier revision and the test results as aggregates in the track E log, by 30 December 12:00 CET. Leave the continuous verifier as it is.
2. **Zahedi** reviews the draft with an independent implementation of the same rules, still without signing.
3. **The director** confirms that the draft implements exactly these rules. If it does, no second owner review is needed. If it departs from them, the draft goes back to Plum.
4. Once the director confirms, Zahedi and Euler sign through the new mode before 31 December 23:55 CET. Euler then activates, reads back and launches the protected comparison as in `bc3b2244`.

**What stays unauthorized:**
- a second use of the contract;
- any other change to the policy or RIGHTS.md;
- a later expiry;
- changes to the continuous verifier;
- release, training, or new signing purposes.

Exact package and pool approvals remain separate.

If any check fails, report the exact check through the director at once.
