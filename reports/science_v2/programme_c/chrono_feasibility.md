# Programme C: first LVR-Chrono feasibility count (Science, 2026-12-22 23:57)

**Context:** owner amendment, Programme C evaluation v2 (445e59c). Training boundary = Mathlib pin
`0c200c9b54fe785fbaeea52be8f47c60245788bc` (3 Dec 2026).

**Method:**
- Compared by declaration name against a shallow clone of current master,
  `e5333192b6c8110bea3536856946caecd04f2065` (22 Dec 2026, 20:59 UTC; toolchain **v4.38.0-rc2**, against the pin's
  v4.37.0-rc2).
- The clone is in scratch, read-only, and was not used for training or tuning. The pinned Lean environment is
  untouched.
- `theorem` / `lemma` names were collected with a source regex. This is an upper-bound screen, not an
  eligibility check.

| Quantity | Count |
|---|---:|
| theorem/lemma names at the pin / at master | 160,280 / 161,410 |
| **names at master absent at the pin** | **1,634** (in 417 files; 397 of them in 65 new files) |
| names at the pin absent at master (removed or renamed) | 504 |

**Reading:**
- At most about 1,600 candidates, and plausibly about 1,100 genuinely new statements once renames are matched
  (504 disappearing names suggest many additions are renames).
- The active rules then remove targets that:
  - need definitions, notation or instances introduced after the pin (the statement must elaborate in the pinned
    environment with pre-target prerequisites only);
  - have term-mode proofs or no tactic proof;
  - are aliases or copies of earlier declarations (equivalence families);
  - depend on v4.38 toolchain features.
- **Rough expectation: about 300–700 eligible targets.** That is enough for a panel of similar size to the old 710,
  but it must be measured (zahedi's census).

**Consequences for the protocol (draft 2):**
- **Denominator and power:** recompute for the actual chrono n. **Correction (23 Dec, from zahedi 040c531):** the
  standard error of a *proportion* (or mean paired difference) grows as the panel shrinks: at n ≈ 400 vs 710 it is
  larger by √(710/400) ≈ 1.33. The earlier "≈ 0.75" applied to the sum, not the proportion, and was wrong as
  stated. A smaller chrono panel therefore *reduces* power at a fixed proportional margin. Recompute from the
  observed pairing structure and family clustering once the panel exists.
- **Not comparable counts:** the 1,634 name additions (pin → 22 Dec master, regex on names) and zahedi's 520 parsed
  signature leads (stable-lock window to 8 Dec) measure different things over different windows. zahedi's
  stable-lock window is the better first source: no toolchain or lock change.
- **Difficulty is unknown:** new Mathlib declarations may be harder or easier than the old dev panel. The symbolic
  baseline (portfolio + grind) must be re-run on the chrono panel. Its solve rate is part of the panel description.
- **Prefix environment:** each target needs the pinned environment plus the pre-target part of its file as it
  exists at master. That source is newer than the pin and may not compile under v4.37. This is the main
  implementation risk, and needs a compatibility test on a sample (zahedi's environment work).
- **Retrospective, not prospective:** these targets appeared after the training snapshot but before the
  model/protocol freeze. Report them as a "retrospective time split".
