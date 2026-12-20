# E48 · Privileged local name diagnostic

No oracle training, generation, verification or proof credit. Score human first-action likelihood in the four existing E46 L models on the same two 512-root panels. Use the current 127-position action bound, unchanged labels and CPU FP32. Pick a human argument missing from the visible goal that is also an earlier local header name. Use the E45 prefix budget and name filter. When possible match an earlier name absent from the human arguments with exactly the same encoded length. Search by recency for the first feasible pair, independently of the model. This tests name relevance conditional on an available local spelling. A syntactic identifier can refer to a different namespace and human first actions are not unique.

Of 952 eligible sites, 326 have a feasible local oracle, with 170 / 156 in panel order. The primary matched comparison covers 227 of those sites, 129 / 98. Compare one oracle name against one decoy. Also report E46 retrieved input and empty context on each subset, and separately the 72 local sites where E46 returned no exact human argument. The latter comparisons can differ in context length. This sample is conditional on human answers. It cannot estimate deployment success.

Reproduce via `THREADS=1 CORES=14-15 bash track_d/cpu.sh track_d.oracle_names inventory`, then `score` in place of `inventory` after all E46 fits. The manifest binds all transformed input and target tensors by digest. Only aggregate statistics leave the local workspace.

## Results · 17:30 UTC

On 227 length-matched sites with 12,202 action labels, the relevant spelling consistently improved human action likelihood. Each pair compares the same fixed model at identical action positions.

| Model and seed | Oracle | Decoy | E46 list | Empty |
|---|---:|---:|---:|---:|
| 11M 29 | .5031 | .6589 | .5553 | .6808 |
| 38M 29 | .5032 | .6629 | .5613 | .6798 |
| 11M 41 | .5060 | .6641 | .5556 | .6937 |
| 38M 41 | .4957 | .6513 | .5417 | .6756 |

Oracle versus decoy removes .156–.160 nats per action position. On the 72 sites with no human argument in the actual list, the oracle instead of that list removes .166–.180 nats. Both capacities can exploit a supplied name and both have headroom when retrieval misses. Name relevance and copying are entangled. No closure probability or width trend follows from this conditional loss. The diagnostic used 3,539.82 CPU seconds and no GPU.
