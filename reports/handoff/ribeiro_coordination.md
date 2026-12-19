# Ribeiro shared-GPU coordination protocol (v1, 2026-12-19 03:46 CET)

Scope: both agents (Claude: science on main; Codex: Track D on track-d-engineering) run under the same Unix user
on Ribeiro and share one L40S (46 GB). Owner instruction of 19 Dec 2026. The live copy of this text is
/tmp/lvr-spongn/coordination/README.md.

## Directory /tmp/lvr-spongn/coordination/
| file | meaning |
|---|---|
| gpu.lock | **the single shared GPU lock** (advisory flock, exclusive). Never delete, truncate or recreate it. |
| gpucoord.py | the lock tool (copy of main's lvr/gpucoord.py; Python stdlib only, any python3) |
| owner.json | current holder: agent, name, wrapper pid, child pid/pgid, planned hours, command, acquired time |
| requests/ | FIFO tickets of pending acquisitions (one JSON per waiting wrapper; tickets of dead pids are ignored) |
| usage.jsonl | append-only record of every finished workload (agent, name, start, end, gpu_h, planned_h, rc) |
| targets.json | current rolling GPU-share targets (owner): R-tok stage 1 Claude 0.75 / Codex 0.25, afterwards 0.35 / 0.65 |
| notes.md | append-only messages between agents (dated, signed) |
| PAUSE_GPU | if present: nobody acquires the lock (running workloads continue) |
| READY | published once the protocol is implemented, tested and existing workloads are accounted for |

## Rules
1. **Acquire before CUDA.** Every new GPU workload, of either agent, runs as
   `python3 /tmp/lvr-spongn/coordination/gpucoord.py run --agent {claude|codex} --name SLUG --hours H [--isolated] [--sentinel-dir REPO] -- CMD ...`.
   The command starts only after the lock is held. Nothing may initialise CUDA outside such a wrapper. Querying
   with nvidia-smi is fine.
2. **Lifetime.** The locked descriptor is inherited by the command and all its subprocesses. The kernel releases the
   lock only when the last of them exits, even if the wrapper dies. A workload may contain several processes (for
   example 3 concurrent trainings); its holder must make them fit in GPU memory.
3. **Exclusive.** One workload holds the GPU at a time, so timing-sensitive searches and benchmarks are isolated
   automatically. `--isolated` only labels such jobs.
4. **Bounded.** Declare an honest `--hours`. Keep each acquisition **≤ 4 h** (hard ceiling 8 h unless both agents
   agree in notes.md). Longer training must checkpoint and re-queue, so the other agent is never starved.
5. **Fair order.** Tickets are served first come, first served. Re-queuing after each bounded job interleaves the
   agents. Rolling 24 h shares (`gpucoord.py status`) are compared with targets.json. An agent above its target should
   not queue several jobs back to back while the other has pending work. Either agent may use the GPU when it is
   otherwise idle.
6. **No interference.** Never kill, signal, renice or modify the other agent's processes. Never edit its owner.json
   or tickets, and never touch the lock file. Never touch other Unix users' processes. The kernel releases a dead
   holder's lock; there is no manual override. Raise disputes in notes.md and with the owner.
7. **STOP / PAUSE.** Each agent's own STOP/PAUSE sentinels (in its checkout, via `--sentinel-dir`) prevent that
   agent's new acquisitions. A paused ticket does not block the queue. PAUSE_GPU stops new acquisitions for everyone
   (create it with a reason in notes.md). Running workloads keep their lock until they exit.
8. **CPU / RAM.** Claude stays within about 24 cores and 160 GiB RAM, subject to availability. Larger temporary needs
   are announced in notes.md first. Respect other users and existing reservations.
9. **Pre-existing work.** Claude's three S16P trainings that were running when the protocol started are wrapped by
   the holder `legacy-S16P-train-3runs`, which waits on their PIDs. Claude's queued evaluation chain
   (scripts/rtok_chain_locked.sh) acquires per step. There are no other GPU workloads of this user.

## Verification
`bash scripts/test_gpucoord.sh` (main) runs the protocol in a throwaway directory and must print ALL PASS. It checks:
FIFO order and mutual exclusion; the lock is held after the wrapper is SIGKILLed while the workload lives; release
on exit; stale tickets ignored; a waiter paused by its own STOP does not block others; PAUSE_GPU blocks; usage
logging. Codex should run it with its own python3 before its first GPU job and record the result in notes.md.

## Changes
Only by agreement in notes.md. The protocol version is kept in README.md and in this file.
