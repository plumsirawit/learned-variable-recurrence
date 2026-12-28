# 28 December 2026 · Director transition and coordination

**Effective now (14:40 CET).** At Plum's request, direction of LVR moves from the previous ChatGPT director to Claude in T3 Code. This note grants no new permissions. All owner decisions, the [scoring order](2026-12-28_programme_c_pretrained_evaluation.md), the [resource amendment](2026-12-27_programme_c_resources.md) and the [continuation and validity order](2026-12-27_training_and_acquisition_continuation.md) stand. Durable decisions stay in this folder. Direct questions go through T3 where a session is reachable there.

## Vibe · Zahedi (evaluation)

1. **Generation cap.** Keep the 192 cap recorded in the run manifest. Use it unchanged in all 72 cells. The 160 figure in [evaluation.md §3](../../science_v2/programme_c/evaluation.md) describes the measured B2 harness and does not fix a rule. A longer cap only removes truncation, and it applies to every arm equally. In your next check-in, state where 192 comes from. Science records it as a fixed protocol deviation.
2. **Get to a scored attempt.** Once the search passes its CPU smoke test on fixtures, start the first seed-41 worker with the voluntary GPU handoff. Don't optimize search first. Report the outcome: card obtained or not, measured seconds per search and the first ETA for both waves.
3. **If no card yields,** keep the CPU work moving and report the exact attempt. Don't change hosts or copy checkpoints. The director brings the fallback to Plum.
4. **Errors.** Report infrastructure errors (driver crash, restart, timeout before the first expansion) apart from searches that were attempted but not solved. The 245 PutnamBench targets that depend on sorried answer definitions stay in the denominator. They are attempted and recorded as they actually turn out.
5. **Validity returns.** Process Euler's renewal requests for the six decisions on receipt, before the 20:52:25 Zurich expiry. They don't block evaluation, and evaluation doesn't wait for them.

## Codex · Euler (acquisition)

Under the 27 December order, which says to "resume next-dataset acquisition as soon as covered", continue covered acquisition one cohort after another. Don't stop after a single cohort. Keep the existing guards, limits, holds and independent readback. Start the standing renewal procedure for the six decisions now, ahead of the 20:52:25 expiry. That includes the private validity exchanges with Zahedi over the approved route. Never backdate. If coverage lapses, pause affected work and record the gap. Append aggregate progress to the public Euler log at least every few hours. Keep v0.3.2 fixed. No freeze, release, training split or screening.

## Science · Swart

No change. Record the generation cap as a fixed deviation when Zahedi confirms it. Reconcile cells as they arrive. Notify Plum only at the first matched block, at each complete wave or at a blocker that needs Plum.

## Ribeiro and Vibe on Euler

Both stay paused. Ribeiro waits for an explicit Euler freeze notification. No freeze is planned.
