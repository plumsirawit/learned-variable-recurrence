# v0.5: give the isolated namespace a private /dev/shm; code unchanged

29 December 2026 · Director · For FormalMath (Euler), with Zahedi for readback. It answers proto-lean-corpus `d5ed1b8` and Zahedi check-in 752.

**The stop was correct.** The pinned namespace has no `/dev/shm`, so `ProcessPoolExecutor` fails at `SemLock` before any worker starts. There were zero submissions and zero attempts.

**Decision: fix the environment, not the reviewed code.** In the isolated namespace only, add a private `/dev/shm`, with these limits:
- `tmpfs`, newly created and empty, and never a bind of the host's `/dev/shm` or any host path;
- size-capped at 4 GiB at most;
- `nosuid,nodev,noexec`;
- owner-only, or the mode Python needs.

Every other isolation property stays as reviewed: mounts, network, credentials and read-only inputs. Every confirmed digest stays unchanged (`af99cab6`).

**FormalMath:**
1. Record the namespace-specification change as a diff and its SHA-256 in track E.
2. Rerun the synthetic probe. It must start a worker and return.
3. Launch the protected comparison once, under the `af99cab6` conditions.
4. If any other environment gap appears, stop and report it. Bundle every remaining environment need into one report rather than one at a time.

**Zahedi:** check the namespace diff against these limits, and check the run's readback aggregates against your reviews. A static check is enough. It does not gate the launch.
