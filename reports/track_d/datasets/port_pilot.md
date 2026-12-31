# E18 · Bounded text-to-kernel pilot

Measure how many apparently usable scripts survive in the current local environment and the cost of doing so. This is a port study. It cannot establish whether a script checked in its original build. No examples enter student training.

Use E16 deduplicated, label-screened and development-screened records, taking the alternative single-distinct-proof table for Goedel. Keep original proof text, exact declaration and whitespace before the proof. Supply a literal by sorry for the proto parser only. Rebuild preambles with Mathlib, allowing only recorded Aesop and simple namespace opens. Drop the unlimited heartbeat request. Reject other preambles and text containing admissions, user commands, options, comments, strings, code execution, explicit metaprogramming or other excluded forms. Preserve original and port identities separately.

For each source, take up to 32 distinct problems per full-length stratum (through 512, 513–2,048, 2,049–8,192 v1 characters including EOS). Iterate proof IDs in deterministic SHA-256 order, one attempt per problem globally within source, no replacement after failures. Include empty and undersized strata. Use one isolated CPU worker with at most 192 inspections per container and bounded wall and memory limits. Record invalid statements separately from proof failures, unsupported syntax and infrastructure errors. Recheck the first two successes per stratum in fresh one-shot containers and compare decisions. Only repeated successes earn clean replay credit. Review the costs before any expansion. No access to private archives or locked sets.

Prepared 256 attempts with SHA256 993bc0aaeb83ad27832073fd015a6bd74152bc9cc8683aa4e6d13769e0d63b29. Eight populated strata of 32 each. Workbook has no eligible example in the longest stratum. Selection order is fixed before inspection. Group execution by source and import header, closing the worker at source boundaries. Record outcomes from the isolated runner. The maximum clean check count is 16. Reproduction uses `bash track_d/port_pilot.sh prepare`, then arguments worker and cold with the pinned proto worktree. These scripts do not alter training eligibility.

## Results

All cells have 32 distinct problems. The length is the v1 character alphabet count for the port including header, full proof and terminator. Inconclusives can include failures during proof execution after successful statement elaboration.

| Source | Length | Statement elaborated | Worker accepted | Inconclusive | Worker wall s | Cold accepted / attempted |
|---|---|---:|---:|---:|---:|---:|
| Workbook | ≤512 | 25 | 7 | 4 | 60 | 2 / 2 |
| Workbook | 513–2048 | 27 | 15 | 6 | 101 | 2 / 2 |
| Numina | ≤512 | 30 | 24 | 4 | 126 | 2 / 2 |
| Numina | 513–2048 | 32 | 26 | 0 | 45 | 2 / 2 |
| Numina | 2049–8192 | 32 | 12 | 1 | 128 | 2 / 2 |
| Goedel SFT | ≤512 | 32 | 29 | 3 | 53 | 2 / 2 |
| Goedel SFT | 513–2048 | 31 | 23 | 1 | 96 | 2 / 2 |
| Goedel SFT | 2049–8192 | 30 | 15 | 2 | 160 | 2 / 2 |

The worker accepted 151 / 256, including 121 multiline bodies. They represent 161,476 of 341,562 full input positions. Other outcomes were 80 proof failures, 13 unsupported statements, eight resource failures and four statement elaboration failures. Mixed source and length strata have deliberately unequal sampling probabilities. This fraction is not an upstream accuracy estimate. Long forms provided many tokens but only 27 / 64 successful ports. Workbook is a tactic source, so a correct intermediate action can fail to close a theorem.

An infrastructure exception stopped the first attempt after 42 records. Resumption used checked records, no proof credit for the exception, and completed all remaining inputs. The full worker cost including interruption was 776.09 s. Saved case times sum to 769.22 s, including 313.47 s in statement checks. Peak observed Lean worker RSS was 6.45 GiB on the resumed process. Cold rechecks consumed 585.89 s and confirmed all 16 early successes. The two approaches share Lean and the helper implementation. They test isolation and state reuse.

### E18b decision after timing

Now check every worker acceptance, including the 16, with a separate fresh Docker invocation of native Lean in file mode, the exact port and a named axiom report. Check both the CLI exit code and axiom whitelist. No proto parser, worker or Python-side statement editing beyond replacing the single terminal placeholder with the exact screened proof. Keep failures, exclude warnings about admissions, and record standalone cost. The gate is whether a faster cold confirmation path yields the same results as the selected one-shot helper. This remains a local port evaluation without external training.

### Independent native outcomes

`bash track_d/port_pilot.sh native` launched the Lean CLI separately for all 151 worker positives. The first pass accepted 146 in 643.76 wall seconds and reproduced 16/16 of the one-shot subsample. Five Goedel SFT scripts exited successfully but printed the unqualified name choice. The fixed whitelist requires Classical.choice. In a separate diagnostic `bash track_d/port_pilot.sh native fullnames` changed only the print command's formatting with pp.fullNames. All five returned the fully qualified Classical.choice alongside propext and Quot.sound in 19.94 seconds. No change to theorem, proof, imports or whitelist. The primary literal readout is 146, the reconciled confirmation count 151 of 256, under this specific local port. These numbers do not retroactively change other experiments. Use fully qualified diagnostics prospectively.

The two implementations use the same pinned Lean and Mathlib. They differ in how they invoke the frontend and obtain the axiom list. The second pass cost 4.40 wall seconds per accepted port including rechecks. The candidate and confirmation paths together cost 1,439.79 wall seconds or 9.54 seconds per confirmed proof, excluding the additional 16-case diagnostic comparison. One container at a time, one core per container. Client CPU in the ledger excludes Docker daemon and child CPU. These results do not certify suitability for training or original-environment verification.

A text-only check of previously saved local results found no shortened choice report or uncertified marker in the eight 512-site E14 result sets, 16,384 human terminal files, 8,157 E15 checks and 30,472 diversity checks present at 20:21 UTC. This is a scan of retained diagnostics, with no claim about missing logs. Results of frozen arms stay unchanged.
