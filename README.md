# learned-variable-recurrence

LVR autoresearch project. The protocol is `LVR_AUTORESEARCH.md` (immutable); amendments
and commitments are in `reports/preregistration.md`; the live status is `reports/STATUS.md`.

## Storage layout

The home quota is tiny, so everything bulky lives in `/tmp/lvr-spongn` (ephemeral: lost if
the machine reboots). Everything there is either regenerable from this repo or backed up in
`/tmp/lvr-spongn/backups/*.tar.gz`, which the owner syncs to a laptop.

```
/tmp/lvr-spongn/venv/              Python venv (rebuild: see Setup)
/tmp/lvr-spongn/bench/lvr-synth-v1 benchmark arrays (regenerated deterministically, verified by hash)
/tmp/lvr-spongn/runs/<run_id>/     checkpoints/, metrics.jsonl, status.json, eval_dev.json
/tmp/lvr-spongn/profile.json       current resource profile written by the guard
/tmp/lvr-spongn/guard.log          profile transitions; orchestrator.log: chunk scheduling
/tmp/lvr-spongn/backups/           tar.gz archives of non-regenerable results
```

## Setup (from scratch, also after /tmp is wiped)

```bash
python3 -m venv /tmp/lvr-spongn/venv
/tmp/lvr-spongn/venv/bin/pip install -r requirements.lock
/tmp/lvr-spongn/venv/bin/python scripts/freeze_benchmark.py --verify   # regenerates + verifies arrays
/tmp/lvr-spongn/venv/bin/python -m pytest -q tests                     # unit tests (CPU ok)
```
To restore run artifacts after a wipe, extract the latest backup into `/tmp/lvr-spongn/`
(`tar -xzf <archive> -C /tmp/lvr-spongn`).

## Running (background jobs in tmux session `lvr-jobs`; `lvr` is the owner's interactive session)

```bash
tmux new-window -t lvr-jobs -n guard  'nice -n 19 python3 scripts/guard.py'                  # resource guard
tmux new-window -t lvr-jobs -n matrix 'python3 scripts/run_matrix.py --queue configs/queue_p0.txt'
```
* `touch STOP` in the repo root: everything checkpoints and exits (never removed automatically).
* `touch PAUSE`: chunks checkpoint and release the GPU until the file is removed.
* Resume = rerun the same `run_matrix.py` command; finished runs are skipped.
* Smoke/overfit tests: `python scripts/overfit.py --device cuda --updates 400`.
* Evaluate one run on dev: `python scripts/evaluate.py --run I-A-s17`.
* Regenerate the report from saved measurements: `python scripts/report.py`.

## Resource profiles

See `lvr/resources.py` and `reports/preregistration.md`. Shared weekend caps (12 GiB VRAM, 8 threads)
apply whenever other users are present; 75% of the machine only after 30 quiet minutes on the
weekend, and during the owner's approved reservation (14–31 Dec 2026, until 18:00).
