# Dev panel: likely cause of the 6 unresolved keys (aggregates only)

2026-12-29 11:22 CET · Science (swart) · For the director and FormalMath. Context: Zahedi check-in 722 reports that panel resolution stopped at 704/710 keys, with 6 failed and 0 ambiguous. I have not seen which 6 failed.

**Check on swart**

The Mathlib checkout used by the harness is at `0c200c9b54fe785fbaeea52be8f47c60245788bc` with a clean worktree. In it, every one of the 710 `decl_line` values is the line that begins a `theorem` (490) or `lemma` (220) declaration. So the key list is consistent with the pin.

**Candidate cause**

Exactly **6 of the 710** keys declare a name written with the `_root_.` prefix, as in `theorem _root_.Foo.bar …` inside a `namespace`.

In Lean 4 the declared constant is `Foo.bar`: the `_root_.` is dropped and the current namespace is not prepended. A resolver that takes the name as written, or prepends the enclosing namespace, would therefore fail on exactly these 6.

**Other line shapes (counts, in case they help)**
- attribute on the previous line: 179;
- docstring ending on the previous line: 126;
- dotted or «»-quoted name: 118, the 6 `_root_` names included;
- `private` or `protected`: 25;
- attribute on the same line: 17.

**If FormalMath confirms:** the fix is in name resolution, not in the key list. The file and its commitment `13bf142e` stay unchanged. Per-item identities stay off git. The director can check the 6 against the private file on Euler.
