# E45 · Supplying names for free generation

## Supply question · 20 December

E37 scored fixed slates where simple spelling almost saturated the primary outcome. E39 and E43 suggest a different question. Can ordinary action imitation use a short, strictly available list of name spellings to generate better tactics without constraining the output vocabulary? Before selecting any training run, count exposed and missing target identifiers in E36's 16,384 preselected **training** sites. Use only the E36 ready sites, retain first-action membership in v2, apply the additional marker and visible-prompt screens, require representability at 127 action positions, and deduplicate by visible goal. Include no new development panel.

Use the existing training character codec. Prepend up to 128 encoded positions of earlier names to the goal with a visible delimiter, leaving the same suffix under the existing 384-position cap. Restrict the entire list and delimiter to free space so that no original goal token is lost. Never truncate a spelling. If there is no room, leave the goal unmodified. Compare recency, E39 goal-exact spelling, E43 full theorem ranking, and a fixed interleaving of goal-exact, E43 and recent. Drop unsafe names and target-declaration references before constructing the list. All available actions and references remain unchanged. The E43 ranking has trained on direct dependencies of some training targets. Count its results as in-sample supply diagnostics. Test a fixed train-only choice on the existing open panels only after the recipe and outcomes are registered.

Count exact spellings of argument tokens absent from the **visible** original goal. Count any hit, all missing argument names present, sites with a label copying an earlier name, coverage of the E36 positive alternatives and sequence lengths. Name coverage only estimates the possibility of copying. It does not imply that the arguments are premises or that a model can copy them. Use no GPU in this inventory.

## Results · 14:35 UTC

From the 16,384 training roots, E36 screened out 549. A further 1,396 did not survive the stricter human-label, marker and visible-goal checks. All 925 E37 sites were retained. Of 14,439 sites, 13,094 have at least one argument token in the recorded action and 12,162 include arguments absent from the visible goal. There were 28,973 distinct missing spellings summed over sites. The goal alone used 2,411,053 positions. At 889 sites there was no room even for a delimiter. Preserve all sites.

| Prefix | Nonempty | Extra positions | Any missing | All missing | Missing names hit | E37 positive hit of 925 |
|---|---:|---:|---:|---:|---:|---:|
| Recent | 13,141 | 1,381,102 | 3,207 | 854 | 3,465 | 809 |
| Goal-exact | 13,141 | 1,371,046 | 3,232 | 869 | 3,490 | 822 |
| Kernel | 12,935 | 1,337,220 | 3,317 | 841 | 3,673 | 456 |
| Interleaved | 13,141 | 1,368,345 | 3,571 | 986 | 3,958 | 834 |

The interleaving begins with the goal-exact rule, then the E43 full theorem ranking, then recency. Keep the first eight distinct eligible names that fit, skipping names too long to fit, with a bracketed space-separated prefix and a newline. No truncation of name spellings or any existing visible goal context. The best supply recovered at least one missing name on 29.4% of missing-name examples, but only 13.7% of missing spellings by count. Among the 925 paired training sites, 834 had at least one E36 verified name in the list. The first-stage audit cost 102.59 CPU seconds. Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.visible_names`. Keep this inventory separate from E42.
