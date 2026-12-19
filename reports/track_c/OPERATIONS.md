# Euler research operations

Owner decisions, 18 December 2026

- Research proceeds independently on track-c-euler. Checkpoint and push regularly without rewriting published history. Leave production and main to Ribeiro.
- Use Codex as author for autonomous research. For decisions made with Sirawit Pongnakintr, use his Git author identity and credit Codex as co-author.
- Send concise progress at milestones and requests for human judgment by host mail with the subject prefix `[LVR-Euler-Codex]`. Use Gmail if host mail fails. Keep personal delivery details outside the research code.
- Bounded overnight Slurm runs are authorized. No additional agents, API spend, GPU jobs on Euler or changes to other projects.

At preflight, the public QoS reported MaxTRESPU cpu=48,mem=128G,gres/gpu=0. This is an upper limit shared with other projects. Three active jobs used 11 CPUs. The home quota showed 30177 MiB used of 42916 soft, 47684 hard, 156k of 450k soft files. Scratch showed 864119180 KiB used of 2441084928 soft, 63861 of 1000000 soft files. Keep small regenerated data under ignored track_c/runs. Use Slurm and one thread for collection and analysis. Check again before scaling up.

```sh
sacctmgr -nP show qos public format=Name,MaxTRESPU,MaxJobsPU
squeue -u "$USER" -o "%.12i %.12j %.2t %.8C %.10m %.24R"
quota -s
lfs quota -u "$USER" "/cluster/scratch/$USER"
```

[ETH login node policy](https://docs.hpc.ethz.ch/hardware/login_nodes/) permits code preparation and debugging. Keep substantive jobs on compute nodes. See also [public share](https://docs.hpc.ethz.ch/users/shareholders/).

## Mathlib storage

[ETH storage rules](https://docs.hpc.ethz.ch/hardware/storage/) cover automatic scratch expiry, quota and job-local temporary storage. Toolchains, prebuilt files and raw checkpoints on global scratch are ephemeral. Retain only while needed. A fresh stage and the pinned scripts replace expired artifacts. For repeated imports, request job-local space with --tmp and use TMPDIR, which Slurm removes at job end. A compute node rejected direct GitHub access. Separate file transfer from substantial preparation and execution. No external service is needed for inference.

## Owner closure decision · 19 December 2026

The first exploratory cycle is closed. The only remaining assignment is the 128-declaration train-only harness-v2 instrumentation check, compatible integration and regression work, a final report and an unmerged pull request from track-c-euler into main. Report the PR link and Track C queue status by email. If GitHub permissions prevent opening the PR, provide the pushed branch comparison instead.

Preserve the 501 unused files and locked evaluations. No GPU work, new resource allocations or additional exploratory studies are authorized for this assignment. Track D remains on hold. Stop after the handoff. Any future Track C cycle needs separate owner authorization.
