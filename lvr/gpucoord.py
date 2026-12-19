#!/usr/bin/env python3
"""Shared GPU coordination on Ribeiro (protocol: /tmp/lvr-spongn/coordination/README.md,
reports/handoff/ribeiro_coordination.md).

One exclusive advisory flock on COORD/gpu.lock serialises GPU workloads of all agents on this Unix account.
A workload is one command (any number of subprocesses); it holds the lock for its whole lifetime because the locked
file descriptor is inherited by the command and all its children: the lock is released by the kernel only when the
last process holding the descriptor exits, even if this wrapper dies.

Fairness: first-come first-served tickets in COORD/requests/ (stale tickets of dead processes are ignored);
jobs must be bounded (declared --hours, recommended <= 4 h); rolling usage is appended to COORD/usage.jsonl and
compared with COORD/targets.json by `status`. New acquisitions are refused while COORD/PAUSE_GPU exists, or while
STOP/PAUSE exists in the caller's --sentinel-dir (default: current directory).

usage:
  python -m lvr.gpucoord run --agent claude --name rtok-search --hours 1.5 [--isolated] -- CMD ARGS...
  python -m lvr.gpucoord status
The lock file is never deleted or recreated. Do not remove it to override ownership.
"""
import argparse
import datetime as dt
import fcntl
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

COORD = Path(os.environ.get("LVR_COORD", "/tmp/lvr-spongn/coordination"))
LOCK, REQ, OWNER, USAGE = COORD / "gpu.lock", COORD / "requests", COORD / "owner.json", COORD / "usage.jsonl"
TARGETS = COORD / "targets.json"


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def tickets():
    out = []
    for p in sorted(REQ.glob("*.json")):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if alive(d["pid"]) and not d.get("paused"):      # paused tickets (own STOP/PAUSE) do not block the queue
            out.append((p, d))
    return out


def blocked(sentinel_dir):
    for f in (COORD / "PAUSE_GPU", Path(sentinel_dir) / "STOP", Path(sentinel_dir) / "PAUSE"):
        if f.exists():
            return str(f)
    return None


def run(a):
    COORD.mkdir(parents=True, exist_ok=True); REQ.mkdir(exist_ok=True)
    fd = os.open(LOCK, os.O_RDWR | os.O_CREAT, 0o664)          # open, never truncate/recreate
    os.set_inheritable(fd, True)
    meta = {"agent": a.agent, "name": a.name, "pid": os.getpid(), "host": socket.gethostname(),
            "planned_h": a.hours, "isolated": a.isolated, "requested": now(), "cmd": " ".join(a.cmd)[:500]}
    tk = REQ / f"{time.time_ns()}_{a.agent}_{os.getpid()}.json"
    tk.write_text(json.dumps(meta))
    t_req = time.time(); said = 0
    try:
        while True:
            why = blocked(a.sentinel_dir)
            if bool(why) != bool(meta.get("paused")):
                meta["paused"] = bool(why); tk.write_text(json.dumps(meta))
            first = tickets()[:1]
            if why is None and first and first[0][0] == tk:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    pass
            if time.time() - said > 600:
                print(f"[gpucoord {now()}] waiting: {why or 'queue/lock busy'}", file=sys.stderr, flush=True)
                said = time.time()
            time.sleep(a.poll)
    finally:
        tk.unlink(missing_ok=True)
    t0 = time.time()
    meta.pop("paused", None); meta.update(acquired=now(), waited_s=round(t0 - t_req))
    p = subprocess.Popen(a.cmd, pass_fds=(fd,), start_new_session=True)
    meta.update(child_pid=p.pid, pgid=p.pid)
    OWNER.write_text(json.dumps(meta, indent=1))
    print(f"[gpucoord {now()}] acquired gpu.lock for {a.agent}:{a.name} child {p.pid}", file=sys.stderr, flush=True)

    def fwd(sig, _f):
        try:
            os.killpg(p.pid, sig)
        except ProcessLookupError:
            pass
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, fwd)
    rc = p.wait()
    # children that outlive the leader still hold the inherited descriptor; wait for the process group to drain
    while True:
        try:
            os.killpg(p.pid, 0)
            time.sleep(5)
        except ProcessLookupError:
            break
    t1 = time.time()
    with open(USAGE, "a") as f:
        f.write(json.dumps({"agent": a.agent, "name": a.name, "start": meta["acquired"], "end": now(),
                            "gpu_h": round((t1 - t0) / 3600, 4), "planned_h": a.hours, "rc": rc}) + "\n")
    try:
        if json.loads(OWNER.read_text()).get("pid") == os.getpid():
            OWNER.write_text(json.dumps({"free_since": now(), "last": f"{a.agent}:{a.name}"}))
    except Exception:
        pass
    os.close(fd)        # no LOCK_UN: the open file description is shared with any surviving child; the kernel
    return rc           # releases the lock when the last descriptor closes


def status(_a):
    print("owner:", OWNER.read_text().strip() if OWNER.exists() else "(none)")
    fd = os.open(LOCK, os.O_RDWR | os.O_CREAT, 0o664)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(fd, fcntl.LOCK_UN); print("lock: FREE")
    except BlockingIOError:
        print("lock: HELD")
    os.close(fd)
    print("pending:", [f"{d['agent']}:{d['name']} since {d['requested']}" for _, d in tickets()])
    tg = json.loads(TARGETS.read_text()) if TARGETS.exists() else {}
    cut = time.time() - 24 * 3600; use = {}
    if USAGE.exists():
        for l in USAGE.read_text().splitlines():
            d = json.loads(l)
            end = dt.datetime.fromisoformat(d["end"]).timestamp()
            if end >= cut:
                use[d["agent"]] = use.get(d["agent"], 0) + d["gpu_h"]
    tot = sum(use.values()) or 1
    print("gpu hours, last 24 h:", {k: round(v, 2) for k, v in use.items()},
          "share:", {k: round(v / tot, 2) for k, v in use.items()}, "targets:", tg.get("share"))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="op", required=True)
    r = sub.add_parser("run")
    r.add_argument("--agent", required=True); r.add_argument("--name", required=True)
    r.add_argument("--hours", type=float, required=True); r.add_argument("--isolated", action="store_true")
    r.add_argument("--sentinel-dir", default=".")
    r.add_argument("--poll", type=float, default=5.0)
    r.add_argument("cmd", nargs=argparse.REMAINDER)
    sub.add_parser("status")
    a = ap.parse_args()
    if a.op == "run":
        if a.cmd and a.cmd[0] == "--":
            a.cmd = a.cmd[1:]
        sys.exit(run(a))
    status(a)


if __name__ == "__main__":
    main()
