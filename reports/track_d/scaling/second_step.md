# E14c · Common intermediate Lean states

Secondary CPU-only diagnostic, chosen after the paired E14 root results. Isolating the second action avoids conditioning on the different sets of states that each model can reach. This diagnostic is specific to states that the goal-name simplifier reaches.

* Begin with E14's same 512 roots. Use the first name slot as a shared opener. Require an independently audited change to a single remaining goal, no direct or follow-up proof from that slot, no recursive name and a clean, reproducible Lean unsolved-goals diagnostic. Take the one printed goal verbatim, stripping the diagnostic label. Do not expose the solution. Preserve records of missing states.
* Compare one more greedy action conditional on that goal for the six paired E14 checkpoints. Also repeat for the two longer fits if complete. Add a new first-name heuristic computed from that same residual goal and plain simp as single-action controls. No teacher output, re-ranking, temperature or retries. Reject self-name references and use the E8 action subset.
* For each candidate compile the composite in the original prefix. Report direct second-step successes. For remaining cases with solely ordinary unsolved-goals diagnostics, distinguish changed and unchanged printed states and try the identical fixed postlude on changed states. Verify every success twice with named axiom checks. Compare additional wins after the full original controls and skip. Use one shared cache of identical scripts, conservative rejections and CPU accounting. Report the number of supported sites, both conditional and all-panel yield and paired file-cluster intervals. A further state change can leave a harder goal.

## Results

The shared first heuristic left 188 eligible single-goal states in 92 files. Ten of these roots had another route through the original control union. The table includes all 188. Progress means changed or successfully completed. Seconds combine actual decode time and separate cold check costs before sharing. Recompiling the shared opener to extract the printed state is common setup.

| Seed | Arm | Progress | Proofs /188 | New after controls and same checkpoint at root | Decode + summed checks, s |
|---:|---|---:|---:|---:|---:|
| — | plain simp | 0 | 0 | — | 0 + 471 |
| — | first name again | 112 | 2 | — | 0 + 822 |
| 17 | reference | 24 | 3 | 3 | 25 + 386 |
| 17 | large | 29 | 2 | 1 | 61 + 437 |
| 17 | compute | 6 | 1 | 1 | 60 + 398 |
| 29 | reference | 29 | 3 | 1 | 25 + 380 |
| 29 | large | 25 | 3 | 3 | 61 + 372 |
| 29 | compute | 2 | 0 | 0 | 61 + 363 |
| 17 | longer reference | 31 | 2 | 1 | 24 + 431 |
| 17 | longer large | 29 | 3 | 3 | 61 + 445 |

All neural second-step wins closed directly. Both name-control wins needed the fixed finisher. The neural wins span just four distinct roots across eight checkpoints, all outside the original and second-step controls. The best count of three equals 1.60% conditional or 0.59% of all 512. This is too sparse to rank full-budget students. The repeated name control is especially good at changing states and rarely closes them. State change is a weak proxy for utility.

The large-minus-reference difference on progress changes sign between seeds, +5 [−2.66,+8.02] and −4 [−7.18,+2.91] pp, with the integer differences in sites and the bracketed file bootstrap intervals in percentage points. The shorter fit loses 18 and 27 progress sites [−14.59,−5.00] and [−20.21,−8.82] pp. At double budget the difference is −2 [−7.98,+5.31] pp. Evaluation required 4,859 CPU seconds for initial extraction, controls and six arms, then 1,048 seconds for both longer arms. Zero additional GPU time. All on reused dev sites.
