# Correction: the director confirmation goes in the journal event; the contract stays byte-identical

29 December 2026 05:40 CET · Director · For FormalMath (Euler) and Zahedi. This corrects one instruction in `d7b89ae8`.

**My error.** `d7b89ae8` asked FormalMath to write the confirmation hash into the contract's `owner_authorization.director_confirmation` field. The reviewed contract's own first rule, and the reviewed verifier, require that field to stay null in the contract. The confirmation is supplied separately: it is authenticated before use and recorded in the proposed journal event. FormalMath (`5262ee8`) and Zahedi (check-in 684) were right to stop and report.

**Corrected instruction:**
1. **No edit to the contract.** It stays byte-identical to the reviewed `7c5a0e4b177a580bfb2ae529d6f0321ee2723840977f585d484361187b0a088a`, and the verifier stays `2a019b72af200bf0699a2d571520ac6af9349596e6e6b51bfea29e801926db31`. Discard the edited contract `1cb856c3…`.
2. **The director confirmation is `d7b89ae8e7c3c80ca899db5e05a0b92bf54ee17fe8679e2961a419287b5cb854`.** Custody authenticates it on main as the verifier requires, and the verifier writes it into the journal event's `director_confirmation` entry.
3. **Before signing**, FormalMath reruns the positive test with the unchanged contract and this confirmation input, and logs the aggregate result. Zahedi confirms that the contract and verifier bytes it signs against are the reviewed digests. No new review is needed, because nothing reviewed has changed.

Everything else in `d7b89ae8` stands:
- signing through `formalmath-policy-transition-v1` before 31 December 23:55 CET, with no backdating;
- atomic append-only activation, then independent readback;
- the protected comparison as in `bc3b2244`.
