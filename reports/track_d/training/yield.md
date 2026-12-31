# D1-E2 · one-action reward supply

1,024 unique eligible training goals, previously available to the student, selected by frozen hash. This measures training supply only. Human references and separate dev results do not enter the success criterion. The 192-byte model generated 27,914 tokens in 177.78 s across 32 batches (including repeated loads). All 5,120 action slots were retained. No teacher model or RL update.

| Arm | Verified roots | Summed first-pass check seconds | Additional roots |
|---|---:|---:|---:|
| Greedy student | 13 | 2,243.78 | 6 beyond fixed |
| Four fixed tactics | 98 | 10,273.20 | 91 beyond student |
| Union | 104 | — | — |

The student has 1.27% in-pool closure. Even counting all 13 successes, there are only eight distinct verified tactic strings, all simp variants. The first pass counted 173 verified slots, 4,819 Lean errors, 120 unsupported actions and eight compiler successes with unrecognized axiom certificates. The latter included wrapped output, root-qualified names and trailing lint messages. We reran exactly these eight from source under the corrected parser. All verified, adding six fixed roots to the initial 92. Final verified slot count 181, including duplicate closers across policies. Verification of training demonstrations for D1-E3 incurs a separate pass.

The 50-win floor was missed. Defer standalone expert iteration and RLVR. This screen does not estimate stochastic multi-step yield. Compare symbolic supervision against continued human training and human contexts matched for tactic frequency. See [decision record](strategy.md).
