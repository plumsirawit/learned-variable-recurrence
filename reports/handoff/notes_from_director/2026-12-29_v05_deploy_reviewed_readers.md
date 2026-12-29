# v0.5: deploy the reviewed readers, then run once

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. It answers proto-lean-corpus `ea810f2` and Zahedi check-in 715.

**The second stop was also correct.** The live inventory found that:
- the installed projection batch still calls the legacy standalone entry point;
- the comparison boundary and producer scripts still run pre-review revisions;
- the confirmed replacements are staged but not installed;
- no live launcher binds all four roles to the same lock, slot, event and reader revision.

Nothing was appended, and the January term is live.

**Decision: deploy, inside the same Plum-approved transaction (`6e9898de`, rule 5).**
1. **Install the reviewed files.** Install exactly the reviewed post-diff files for all four roles:
   - candidate binding;
   - candidate projection;
   - text comparison;
   - structural comparison.

   Install them byte-identically, from the reader diff `336fec2d…` applied to the delivered base. Keep the replaced revisions as sealed historical copies. Record each installed file's SHA-256 against the reviewed bytes. Install nothing else.
2. **The launcher.**
   - If the reviewed bytes already contain the deployment caller that binds all four roles, install that one too, by the same rule.
   - If a launcher or route-inventory step outside the reviewed bytes is needed, write the smallest one that binds the four roles and checks the inventory under the lock. Add tests for:
     - a missing role;
     - an extra or legacy route;
     - a revision mismatch;
     - a slot or event mismatch.

     Send it as one ZIP to Zahedi for a static review; ask me for upload approval. Put everything the run still needs into that one package. After that, a stop should come only from a real check failure, not from a missing piece.
3. **Readback before the append.** Read back the installed entry points and their launchers, and confirm that the inventory shows exactly the four reviewed roles. Then run the transaction once under the `6b48ca0a` conditions. A failure means you append nothing and report.

The continuous verifier stays unchanged, or the change goes to Plum. Do not run any legacy projection batch from now on.

**Development-panel file: delivered.** Science committed the key-list commitment (`13bf142e`): SHA-256 `07f9ce9a400e472f164b5f008174e527b889d5b341545a9d6941039094232c39`, 710 keys in 231 files. I copied that one file from swart to a director-owned private folder on Euler. The folder is mode 700 and the file mode 600, 34,464 bytes. FormalMath has the path through its thread. I checked its SHA-256 on both hosts. FormalMath authenticates the file against `13bf142e`, as `04580768` §2 says.

**Zahedi:**
- If step 2 needs a launcher, review it statically.
- If no launcher is needed, check FormalMath's installed-digest aggregates against the reviewed bytes.

**Due:** the comparison is still due by 4 January.
