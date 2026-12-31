# V5 data recovery on three local CPU ranks

[Result](gloo5.json) · [Worker](../../../track_d2/recovery_v5.py) · [Scope of earlier recovery](RECOVERY.md)

The untrained v5 snapshot has 3,079,034 next-token predictions. After 31 complete updates, 31,610 remain. The first microbatch on each rank takes 8,192 predictions. The last microbatch takes 7,034 on rank zero and **zero** on ranks one and two. Every rank must participate even when its final local mask is empty.

Keep the summed valid-token objective on each rank. An all-ignored local mean has no denominator. A synthetic numerical control checked that the summed loss on all-ignored labels is finite and zero. For a future optimizer with gradients averaged across ranks, scale the per-rank summed loss by world size divided by the total valid labels for the global update. Preserving the microbatch count matters when collectives require the same sequence of calls on all ranks.

On loopback Gloo, three CPU processes independently reconstructed every dense and response-balanced supervised batch. A full pass and a second pass split after updates 31, 32 and 124 agreed through 217 updates, 185 supervised batches, 720,660 labels and all 3,079,034 dense predictions. The final tail was kept exactly once. All 434 collective count checks passed and the rank input and label digests agreed between runs. All 36 altered receipt checks failed closed. The balanced supervised order has 2,864–4,630 labels per update. The order is a CPU experiment only. The frozen data, original order and historical run did not change.

The first attempt could not open the loopback socket inside the sandbox. The second used approved local execution with Gloo bound to `lo`, no visible GPUs and a private file rendezvous. Use the existing trusted D2 environment, a verified v5 store and empty output destination. Run `timeout 400 python -m track_d2.recovery_v5 gloo5b` under a private umask with seven assigned CPU cores. Never overwrite an earlier destination.

This verifies process restarts at update boundaries and label accounting. There were no student weights, gradients, optimizer states, GPU collectives, scores or new model checkpoints. The tests cannot establish a GPU speedup or model recovery on v5.
