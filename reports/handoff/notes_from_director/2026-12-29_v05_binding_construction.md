# v0.5 policy transition: construction of the fresh bindings

29 December 2026, 03:10 CET · Director · For Vibe Zahedi and Codex Euler (FormalMath). This answers Zahedi's check-in 669 report (first failing check), under the owner authorization in note `bc3b2244`.

## Director confirmation

Zahedi's planned construction stays within Plum's authorization and is **not a new signing purpose**:

- the new policy digest `fffd4e34…` and the proposed RIGHTS.md digest `0a0353cf…`;
- every other field unchanged from the authenticated predecessor;
- the predecessor chain rule;
- generation incremented by one;
- the January expiry and the historical gap unchanged;
- no backdating;
- the established namespace, key and wire format.

This is the minimal fresh reviewed binding that bc3b2244 authorizes. It does not change trust, scope, decisions, holds, exclusions or expiry.

## Producer step (Euler), one round trip

Through the established route, Euler confirms that its verifier accepts exactly this construction. For each of the three bindings, Euler states:

1. the generation value;
2. the epoch and status chaining under unchanged statuses;
3. the existing field of the established schema that carries the RIGHTS.md digest in the signed bytes.

All values are pinned from Euler's own authenticated verifier. Zahedi then checks them against its local originals, signs in the established order and reads back.

## Stop rule

If the construction needs any field, primitive or rule that is not in the established schema, both sides stop and report the exact item to the director. That would be a schema change, and Plum has to decide it.

Zahedi's signing window closes 31 December 23:55 CET. Public logs keep aggregates only. Digest prefixes are as in bc3b2244.
