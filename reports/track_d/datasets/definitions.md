# E31 · Mathematical definitions and prose inside the train frontier

The rich streams used theorem statements, proofs, states and tactics. Measure an additional kind of formal pretraining material before claiming the screened library is exhausted. Read only defnInfo and inductInfo names and source ranges from the same 3,760 v2 training modules as E16. Require original source blob identity, a matching user-facing name span and a supported header. Count documentation attached to selected definitions independently. Do not read dependencies as extra sources or add content from test, reserve or competition files. Use the original pinned Mathlib Apache-2.0 provenance. No new training decision.

Six preselected E29 smoke groups yielded 1,354 ranges in 136 modules over 3.78 seconds on six single-threaded processes. Some names are generated constants and some spans refer to aliases or generated definitions. Inspect all 157 groups, filter by form and contamination, then report distinct positions with the existing alphabet and the amount repeated across corpora.

## Inventory · 06:32 UTC

All 3,760 modules yielded 32,494 candidate source ranges. Exclude 21,355 generated, unsupported or ambiguous forms, 450 marker or length exclusions, 400 name or text overlap flags and 29 repeated normalized bodies. Of 10,260 retained declarations across 2,096 files there are 6,772 defs, 1,708 named instances, 1,199 abbreviations, 341 classes, 136 structures and 104 inductives. The filter uses the original source span, selection range and exact final name, with at most a single simple documentation comment before a recognized declaration. The development header comparison and benchmark marker exclusions are lexical. The collection is a sizing candidate. No semantic deduplication, extract-in-isolation verification or training use.

* Source bodies contain 2,083,369 encoded positions. Documentation contributes 1,053,943 positions from 8,827 entries. With normalized comment delimiters and one terminator per declaration the combined stream is 3,218,188 positions. 1,247 entries exceed 512.
* There are 6,285 distinct complete input blocks with shifted targets, totaling 3,217,920 positions. No block exactly repeats one in either seed's E29b expanded pool. Of 100,027 distinct aligned 32-position spans, 519 / 529 recur there. Alignment suppresses many matches. The current combined arithmetic ceiling rises to 96,537,088 positions. A longer action tail changes the exclusion list and could materially lower that count.
* Run `THREADS=1 CORES=10-15 bash track_d/cpu.sh track_d.definitions smoke`, then `all` with the same command, and `THREADS=2 CORES=10-11 bash track_d/cpu.sh track_d.definition_pool`. Source hashes, selections and counts remain private. The three calls took 3.78, 51.83 and 9.58 seconds respectively, reusing the pilot batches.

## E31b · How much remains after a longer supervised tail?

Extend each seed's actual E23 sampling stream with replacement. Reproduce the first 3,200 tail batches exactly and check the corresponding H prefix. Apply E23's exclusion by visible encoded prompt at each length. Pack every available H row in the same randomized order until fewer than 513 positions remain. Allow all C, K and definition blocks and deduplicate each complete H input against that union. This relaxes the E29b component ratios and counts positions, including repeated subsequences, inside distinct blocks. It is a sizing upper bound on this source collection. No model created.

| Action steps | Supervised prompts 29 / 41 | Action labels, M | Remaining H rows | All candidate dense positions | Average passes for 250M |
|---|---:|---:|---:|---:|---:|
| 3,200 | 81,646 / 81,682 | 3.84 / 3.85 | 139,785 / 139,759 | 104,194,048 / 104,096,768 | 2.40 |
| 6,400 | 133,063 / 132,789 | 7.67 / 7.69 | 87,725 / 88,036 | 89,185,280 / 89,185,792 | 2.80 |
| 12,000 | 181,159 / 181,256 | 14.39 / 14.42 | 39,341 / 39,268 | 75,177,472 / 75,168,768 | 3.33 |

The 3,200-step ceiling exceeds 96.54M because this audit includes C and H blocks outside the frozen 1:3 mixture. Each of the six cases yielded zero duplicate 512-input blocks. E31b only excludes supervised prompts from H. Reuse across formal proof streams at theorem level and exposure of action substrings remain possible. Reproduce with `THREADS=2 CORES=10-11 bash track_d/cpu.sh track_d.tail_supply`. The audit rebuilt E31, checked the prior result and measured all six combinations in 24.58 seconds.
