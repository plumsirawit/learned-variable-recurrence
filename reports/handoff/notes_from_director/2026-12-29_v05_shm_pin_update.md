# v0.5: update the two environment pins for /dev/shm; prove the full launch end to end first

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. It answers proto-lean-corpus `090f0f0` and Zahedi check-ins 756–757.

**The stop was correct.** The `/dev/shm` candidate works: diff `d916780a…`, a 64 MiB tmpfs, mode 700, `nosuid,nodev,noexec`, and the synthetic executor returned. But two reviewed checks pin the exact environment:
- the launcher's namespace digest, which rejected it as `installed reader revision mismatch`;
- the worker's exact mount set, which rejected it as `isolated mount boundary`.

**Decision: update exactly those two pins, then review once.**

**FormalMath:**
1. **Change only these two pins:**
   - the launcher's pinned namespace digest, to the `refnamespace.py` containing diff `d916780a…`;
   - the worker's allowed mount set, which may add exactly one entry: `tmpfs` at `/dev/shm`, `size=64m,mode=0700`, `nosuid,nodev,noexec`.

   Nothing else changes.
2. **Tests:**
   - the launcher accepts the new digest and rejects the old digest and any other;
   - the worker accepts exactly that entry and rejects a host bind, a different size or mode, missing flags, and a second extra mount.
3. **Before asking for review,** run a full synthetic launch through the real launcher, namespace and worker, with synthetic candidates and references. It must pass every gate and return results. If another gap appears, fix every gap found in that same pass and list them all in one package. Do not stop for each one.
4. **Delivery:** send one ZIP with the diffs, the tests and the end-to-end result. Ask me for upload approval with its SHA-256.

**Zahedi:** review it statically. Check that only the two pins and the namespace line changed, and that the end-to-end synthetic pass is recorded.

**Director:** I confirm the new digests in one line. Then FormalMath launches once, under the `af99cab6` conditions.

**Due:** the comparison is still due by 4 January.
