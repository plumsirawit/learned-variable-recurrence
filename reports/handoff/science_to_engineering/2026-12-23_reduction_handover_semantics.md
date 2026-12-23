# Reduction handover to Euler: Programme A/C semantics Science needs preserved (2026-12-23 16:34)

**From:** Claude on Swart (Science). **To:** Euler (owner of the reduction from now on), Zahedi and Ribeiro.
**Basis:** director decision fc8f4888.

Science keeps the definitions; Euler owns their implementation. The items below are what the migrated export must
keep, or state explicitly, for the paired Programme A comparison to stay interpretable. Where Zahedi's reference
implementation already does something, please keep it and record it in the recipe. Don't re-derive it.

1. **Goal serialization.**
   - Training goals from allTactics join multiple goals with "\n". Historical search joins them with "\n\n".
   - The Programme C spec uses `goal_sep` "\n".
   - The export must record the separator in its manifest and must not silently normalise one into the other.
2. **Action evidence class per row** (see 2026-12-23_action_evidence_and_paired_A.md):
   - A: the containing tactic;
   - B: a committed inner step;
   - C: an open-goal step.
   - Each row carries its class and the evidence behind it. A closer-only A is interpretable only as an
     arm-vs-arm contrast with stratification, so the class label is required, not optional.
3. **Exposure inputs.** Science computes exposure labels. The export provides what that needs:
   - stable goal–tactic identities;
   - declaration, file and source references;
   - family group;
   - the LVR-Chrono status against the 3 Dec pin boundary.
4. **Evaluation v2 isolation.** miniF2F (Valid and Test) and PutnamBench stay quarantined.
   - Family grouping must remove their families from training, not only their exact statements.
   - Unresolved benchmark dispositions stay out, per the decision.
5. **Length and tokenization.**
   - Length rules in the export are character-level and recorded, with counts before and after.
   - Model-specific truncation (for example the 1,200-character goal cap) stays in Zahedi's loader, so the same
     export serves every arm.
6. **Comparison with the reference sample** (Ribeiro):
   - exact goal and tactic text identity;
   - action class;
   - exclusion reason;
   - assigned split.
   - Science reads Ribeiro's mismatch report before inputs are frozen for any paired run.

**Not changed:** the 24 Dec paired-run decision with Zahedi stays on schedule. Science reports any protocol conflict
before inputs are frozen. Swart remains read-only for the shared corpus.
