#!/usr/bin/env python3
"""GPU queue runner with a courtesy watchdog (v2-D2).

Rule (owner, 14 Dec): use the GPU only while no other user has a GPU compute process; cap VRAM per job;
release if another user's process appears; never touch their processes.
- Launches up to MAXJ jobs (train script given by --script), each with device=cuda and vram_frac (default
  0.10 of the card per job, so 4 jobs <= ~18 GB in total).
- Every 20 s: if nvidia-smi lists a compute process not owned by me (checked twice, 5 s apart), it
  terminates ONLY its own children (by PID), writes /tmp/lvr-spongn/GPU_BLOCKED, and relaunches the
  interrupted jobs from scratch once no other process has been seen for 10 min.
- Honours STOP (no new launches; finish) and PAUSE (no new launches) sentinels in the repo root.
Usage: run_queue_gpu.py queue.jsonl [--maxj 4] [--script scripts/train_v2d2.py] [--threads 2]
Update 2026-12-14 21:05 (owner: no GPU/CPU caps this week): default --on_foreign notify emails the owner (at most
hourly) when another user's GPU process appears and keeps running; --on_foreign stop restores the old courtesy
watchdog. Default vram_frac 0.95, nice 0.
"""
import argparse
import json
import os
import pwd
import signal
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RUNS = Path(os.environ.get("LVR_RUNS", "/tmp/lvr-spongn/runs_v2d"))
PY = "/tmp/lvr-spongn/venv/bin/python"
ME = pwd.getpwuid(os.getuid()).pw_name
BLOCK = Path("/tmp/lvr-spongn/GPU_BLOCKED")


def log(msg):
    print(time.strftime("%F %T"), msg, flush=True)


def foreign_gpu_pids():
    try:
        out = subprocess.run(["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=30).stdout
    except Exception as e:                       # cannot tell: be conservative
        log(f"nvidia-smi failed ({e}); treating as busy")
        return ["?"]
    bad = []
    for p in out.split():
        if not p.strip().isdigit():
            continue
        try:
            owner = pwd.getpwuid(os.stat(f"/proc/{p}").st_uid).pw_name
        except Exception:
            owner = "?"                          # not visible: treat as someone else's
        if owner != ME:
            bad.append(f"{p}:{owner}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("queue")
    ap.add_argument("--maxj", type=int, default=4)
    ap.add_argument("--script", default="scripts/train_v2d2.py")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--vram_frac", type=float, default=0.95)   # owner 14 Dec 21:05: no caps this week
    ap.add_argument("--nice", type=int, default=0)
    ap.add_argument("--on_foreign", choices=["notify", "stop"], default="notify",
                    help="notify: email the owner (<= 1/h) and keep running; stop: old courtesy rule")
    a = ap.parse_args()
    specs = [json.loads(s) for s in open(a.queue) if s.strip()]
    todo = [s for s in specs if not (RUNS / s["name"] / "result.json").exists()]
    running = {}                                 # name -> (Popen, spec)
    clear_since = time.time() if (not foreign_gpu_pids() or a.on_foreign == "notify") else None
    last_mail = 0.0
    log(f"queue {a.queue}: {len(todo)} to run, maxj {a.maxj}")
    while todo or running:
        for name, (p, s) in list(running.items()):
            rc = p.poll()
            if rc is not None:
                del running[name]
                ok = (RUNS / name / "result.json").exists()
                log(f"done {name} rc={rc} result={'yes' if ok else 'NO'}")
        bad = foreign_gpu_pids()
        if bad:
            time.sleep(5)
            bad = foreign_gpu_pids()
        if bad and a.on_foreign == "notify":
            if time.time() - last_mail > 3600:
                last_mail = time.time()
                log(f"other GPU process(es) {bad}: notifying owner, keeping my {len(running)} job(s)")
                try:
                    sys.path.insert(0, str(REPO)); from lvr.notify import send
                    send("[LVR] Another user started a GPU job while ours run",
                         f"{time.ctime()}: foreign GPU process(es) (pid, user) {bad} appeared while {len(running)} of my "
                         f"jobs from {a.queue} are running. Per your instruction I keep running and do not touch theirs. "
                         "Reply or create STOP/PAUSE in the repo if you want me to release the GPU.")
                except Exception as e:
                    log(f"notify failed: {e}")
            bad = None
        if bad:
            if running or clear_since is not None:
                log(f"other GPU process(es) {bad}: releasing GPU, stopping my {len(running)} job(s)")
            BLOCK.write_text(f"{time.ctime()} {bad}\n")
            for name, (p, s) in list(running.items()):
                p.send_signal(signal.SIGTERM)
                try:
                    p.wait(60)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
                todo.insert(0, s)
                del running[name]
            clear_since = None
        else:
            if clear_since is None:
                clear_since = time.time()
                log("GPU clear of other users; waiting 10 min before (re)launching")
            if BLOCK.exists() and time.time() - clear_since >= 600:
                BLOCK.unlink()
        can = (clear_since is not None and not BLOCK.exists() and not (REPO / "STOP").exists()
               and not (REPO / "PAUSE").exists())
        while can and todo and len(running) < a.maxj:
            s = dict(todo.pop(0))
            s.update(device="cuda", threads=a.threads, vram_frac=a.vram_frac)
            f = open(RUNS / f"{s['name']}.out", "w")
            env = dict(os.environ, OMP_NUM_THREADS=str(a.threads))
            p = subprocess.Popen(["nice", "-n", str(a.nice), PY, a.script, json.dumps(s)],
                                 cwd=REPO, stdout=f, stderr=subprocess.STDOUT, env=env)
            running[s["name"]] = (p, s)
            log(f"launch {s['name']} pid={p.pid}")
            time.sleep(3)
        if (REPO / "STOP").exists() and not running:
            log("STOP sentinel: exiting"); return
        time.sleep(20)
    log(f"queue {a.queue} finished")


if __name__ == "__main__":
    main()
