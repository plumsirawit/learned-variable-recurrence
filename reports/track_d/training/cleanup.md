# D1-E8a · Can a first tactic help a fixed finisher?

Frozen before checking. D1-E6 found zero residual solves in 453 one-step attempts per arm. The data are human next tactics, many of which open further goals. The E5 grammar accepts only 139 of the 453 corresponding first human actions. Separate poor coverage, intermediate progress and the ability to finish.

Reuse E5's 453 development misses. For each try a single first action, then on every remaining goal take the first closing tactic of simp_all, aesop or grind in that order. Check the original source prefix and the named declaration's axioms. Replay every positive with a fresh compiler. Count unsupported, failed and timed-out scripts as misses. No recycling slots. No locked sources. Preserve the earlier measurements unchanged.

Compare skip (finisher alone), simp, ext, the top lexical proposal, and one greedy action each from T and J. Include the actual first human action as a separate, privileged diagnostic only. Never train on it, use it to choose proposals or combine it with deployable results. Report each arm, paired differences, gains over the union of the four cheap controls and time. This measures one proposal slot per arm with a common fixed postlude. Compiler effort can differ.

Expand syntax only for common simple human actions with identifier or placeholder arguments, introductions, and rewrite lists. No user-supplied tactic sequences. Lean checks remain in original source prefixes with no arbitrary generated commands. Treat the grammar as part of this pipeline. A successful first human action is an opportunity diagnostic, not a mathematical upper bound. A zero result would motivate investigating richer proof trajectories and a broader action space. Any neural gain must survive a second panel with multiple seeds before scale-up.

## Results

Each arm had 453 residual slots. All credited successes passed independent rechecks.

| Opening | Successes | Unsupported | Other failures | CPU seconds incl. replay |
|---|---:|---:|---:|---:|
| skip | 0 | 0 | 453 | 1,242 |
| simp | 1 | 0 | 452 | 1,179 |
| ext | 1 | 0 | 452 | 1,123 |
| Lexical first | 3 | 3 | 447 | 1,097 |
| T greedy | 3 | 99 | 351 | 875 |
| J greedy | 1 | 122 | 330 | 840 |
| Human reference, privileged | 122 | 216 | 115 | 938 |

The four cheap controls together added five distinct proofs. T and J added three and one beyond that union, with no overlap. Against lexical first, T exchanged three wins for three losses (paired p=1) and J gained one and lost three (p=0.625). Human first actions show many closable roots, but their use requires knowledge of the solution. Generation costs for T and J were already charged in E7.

**Failure analysis.** All four model successes had already closed without the finisher. E7 T also solved two more. On those two the appended postlude triggered an unknown-tactic error even though the generated simplification had already closed the goal. Original imports differ by file. Similarly, E8 lost one lexical success. Keep the frozen scores. For future search check a standalone action before appending automation or ensure the suffix is available in that environment. Never fix missing tactics by importing extra modules. The primary E9 comparison retains the registered finisher. Summarize any direct recovery separately.
