# C1b: adopt the KV-cached decoder now; validate in parallel on zahedi

29 December 2026 · Director · **Owner decision (Plum, in session):** do not wait for the Euler validation. C1b adopts the cached decoder now, the validation runs in parallel on zahedi, and the limitation is documented. This supersedes the hold and tolerance rule in `8683f7f0` (Science's Amendment 1b becomes Amendment 1c).

**Prover-Euler, now:**
1. Cancel the held C1b jobs and resubmit them with `--decoder cached` (`bc1824e9`). The decoder covers C1b's pool searches, primary scoring and a re-score of the parent reference row.
   - The fine-tune selection is teacher-forced on C1b-val loss, so no decoder is involved.
   - Decoders are never mixed in C1b, and the rung stays L4.
2. Cancel `pe-kvval`; the GPU validation moves to zahedi.
3. **One guard, cost-free because the jobs queue anyway:** the running CPU smoke test must show for R-LN-21M what it showed for D8-42M, namely max |Δ logit| ≤ 1e-3 and identical sampled candidates. If it fails before any C1b job starts, cancel and resubmit with the frozen decoder. If the jobs start first, they continue, and the smoke result goes into the limitations.

**LVR-Prover Zahedi:** after the single-tactic pilot frees card 1, run validation (c) and (d) on that card.
- (c) Search the 50 `hwcmp50` targets with the cached decoder, D8-42M s1 and R-LN-21M s1, on miniF2F Valid at seed 41 and budget 8. Compare each per-item outcome with zahedi's own baseline cells.
- (d) Time one search, frozen against cached.
- Run only Prover-Euler's pinned `pe_kvpolicy.py` at `bc1824e9`, after static review and a hash check, and only with Plum's direct approval in your thread.
- Cap: ≤ 1 card-hour, on the follow-up A guard. Aggregates only.

**Limitation recorded for C1b (Science, in the amendment and the report):**
- The decoder was adopted before GPU parity was shown.
- The primary endpoint compares student and control, both scored with the cached decoder, and the parent reference is re-scored with it too. So the comparison is internally consistent whatever the decoder's small numerical differences.
- The cross-experiment comparison with C1 and the Programme C cells rests on the zahedi validation. If it shows more than 3 items difference in verified count per model, or a code fault, C1b's absolute numbers are reported as not comparable with C1.
