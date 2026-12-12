#!/usr/bin/env python3
"""Launch/resume a queue of runs, one GPU job at a time, in short checkpointed chunks.
    python3 scripts/run_matrix.py --queue configs/queue_p0.txt
Before every chunk: STOP/PAUSE sentinels, resource profile (guard), GPU contention.
Each chunk runs at the profile's nice/ionice and thread caps.  After a run finishes:
dev evaluation, ledger row, budget update, short email.  Exits when the queue is drained,
on STOP, or when the authorized window has ended."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.notify import send  # noqa: E402
from lvr.resources import REPO, ROOT, current_caps, gpu_status, presence, sentinel  # noqa: E402

PY = str(ROOT / "venv" / "bin" / "python")
LEDGER = REPO / "reports" / "experiment_ledger.tsv"
BUDGET = REPO / "reports" / "budget.json"
LOG = ROOT / "orchestrator.log"
RESERVE_GIB = 12.0
RELAXED_RESERVE_GIB = 2.0
IDLE_UTIL = 5.0
COLS = ["run_id", "arch", "seed", "objective", "params", "parent", "status", "updates", "examples",
        "train_flops", "budget_frac", "gpu_active_h", "peak_reserved_gib", "dev_iid", "dev_ood",
        "test", "commit", "config", "artifacts", "finished"]


def log(msg):
    line = f"{time.strftime('%F %T')} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def run_status(rid):
    p = ROOT / "runs" / rid / "status.json"
    return json.loads(p.read_text()) if p.exists() else {}


def gpu_gate(caps) -> str | None:
    """None if we may start a GPU chunk now, else reason to defer.
    Reserve for others: RESERVE_GIB (12) normally.  Owner guidance (2026-12-12): 12 GiB is an upper
    bound; a smaller reserve (RELAXED_RESERVE_GIB) is used when the other GPU job is idle
    (mean util <= IDLE_UTIL over a 60 s sample).  Running chunks yield if device free memory
    drops below MIN_FREE_GIB (see training.py), so a waking job can reclaim memory promptly."""
    try:
        g = gpu_status()
        pres = presence()
    except Exception as e:  # noqa: BLE001
        return f"gpu/presence check failed: {e!r}"
    free_gib = (g["total_mib"] - g["used_mib"]) / 1024
    if caps.profile == "reserved":
        return None if free_gib >= caps.vram_gib * 0.5 else f"free VRAM {free_gib:.1f} GiB too low"
    u = None
    if pres["other_gpu_procs"]:
        utils = []
        for _ in range(12):
            utils.append(gpu_status()["util"])
            time.sleep(5)
        u = sum(utils) / len(utils)
        if u > 80:
            return f"another user's GPU job is busy (util {u:.0f}%)"
    reserve = RELAXED_RESERVE_GIB if (u is not None and u <= IDLE_UTIL) else RESERVE_GIB
    if free_gib - caps.vram_gib < reserve:
        return f"free VRAM {free_gib:.1f} GiB leaves < {reserve} GiB reserve after our cap (util {u})"
    if reserve != RESERVE_GIB:
        log(f"relaxed reserve {reserve} GiB: other GPU job idle (util {u:.1f}%), free {free_gib:.1f} GiB")
    return None


def commit_hash():
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def ledger_row(rid, cfg, st, head):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    if not LEDGER.exists():
        LEDGER.write_text("\t".join(COLS) + "\n")
    obj = "+".join(s["objective"] for s in cfg["stages"])
    row = {"run_id": rid, "arch": cfg["arch"], "seed": cfg["seed"], "objective": obj,
           "params": head.get("params", ""), "parent": Path(cfg.get("parent", "")).parent.parent.name,
           "status": st.get("status", ""), "updates": st.get("updates", ""), "examples": st.get("examples", ""),
           "train_flops": f"{st.get('flops', 0):.4g}", "budget_frac": f"{st.get('frac', 0):.3f}",
           "gpu_active_h": f"{st.get('active_s', 0) / 3600:.3f}",
           "peak_reserved_gib": f"{max([c.get('peak_reserved_gib', 0) for c in st.get('chunks', [])] or [0]):.2f}",
           "dev_iid": json.dumps(head.get("dev_iid", "")), "dev_ood": json.dumps(head.get("dev_ood", "")),
           "test": "unopened", "commit": commit_hash(), "config": f"configs/runs/{rid}.json",
           "artifacts": str(ROOT / "runs" / rid), "finished": time.strftime("%FT%T%z")}
    with open(LEDGER, "a") as f:
        f.write("\t".join(str(row[c]) for c in COLS) + "\n")


def update_budget():
    tot = 0.0
    for p in (ROOT / "runs").glob("*/status.json"):
        if p.parent.name.startswith("smoke-"):
            continue
        tot += json.loads(p.read_text()).get("active_s", 0.0)
    b = json.loads(BUDGET.read_text()) if BUDGET.exists() else {"weekend_cap_h": 24, "december_cap_h": 90}
    b["gpu_active_h_runs"] = round(tot / 3600, 3)
    b["updated"] = time.strftime("%FT%T%z")
    BUDGET.write_text(json.dumps(b, indent=1))
    return b


def chunk(rid, caps, max_s):
    env = dict(os.environ)
    for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        env[v] = str(caps.threads)
    io = ["ionice", "-c", "3"] if caps.nice >= 15 else ["ionice", "-c", "2", "-n", "7"]
    cmd = ["nice", "-n", str(caps.nice)] + io + [PY, str(REPO / "scripts" / "train.py"), "--run", rid,
                                                 "--max-seconds", str(max_s)]
    log(f"chunk {rid} profile={caps.profile} nice={caps.nice} threads={caps.threads} vram<={caps.vram_gib}")
    p = subprocess.run(cmd, env=env, cwd=REPO, timeout=max_s + 1800)
    if p.returncode != 0:
        log(f"chunk {rid} exited with code {p.returncode}")
    return run_status(rid).get("status", "crashed" if p.returncode else "unknown")


def finish(rid, cfg, st):
    caps = current_caps()
    io = ["ionice", "-c", "3"] if caps.nice >= 15 else ["ionice", "-c", "2", "-n", "7"]
    p = subprocess.run(["nice", "-n", str(caps.nice)] + io + [PY, str(REPO / "scripts" / "evaluate.py"), "--run", rid],
                       capture_output=True, text=True, cwd=REPO, timeout=7200)
    head = {}
    if p.returncode == 0 and p.stdout.strip():
        head = json.loads(p.stdout.strip().splitlines()[-1])
    else:
        log(f"evaluate {rid} failed: {p.stderr[-2000:]}")
    ledger_row(rid, cfg, st, head)
    b = update_budget()
    body = (f"Run {rid} finished with status '{st.get('status')}'.\n\n"
            f"Updates {st.get('updates')}, examples {st.get('examples')}, budget fraction {st.get('frac', 0):.3f},\n"
            f"GPU-active {st.get('active_s', 0) / 60:.1f} min (total so far {b['gpu_active_h_runs']:.2f} h).\n\n"
            f"Dev headline (exact match, macro over 4 tasks):\n{json.dumps(head, indent=1)}\n\n"
            "Dev results are preliminary; the locked test split is unopened.\n"
            "Details: reports/runs/<run>.json and reports/experiment_ledger.tsv in the repo.\n")
    send(f"Run finished: {rid}", body)
    log(f"finished {rid}: {json.dumps(head)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True)
    ap.add_argument("--chunk-seconds", type=int, default=900)
    a = ap.parse_args()
    queue = [l.split("#")[0].strip() for l in (REPO / a.queue).read_text().splitlines()]
    queue = [q for q in queue if q]
    log(f"orchestrator start, queue={queue}")
    while True:
        if sentinel("STOP"):
            log("STOP sentinel: exiting"); return
        if sentinel("PAUSE"):
            time.sleep(60); continue
        caps = current_caps()
        if caps.profile == "ended" or not caps.gpu_allowed:
            log(f"profile {caps.profile}: no GPU work allowed; exiting"); return
        pending = []
        for rid in queue:
            st = run_status(rid)
            if st.get("status") in ("done", "failed_nan", "failed"):
                continue
            cfg = json.loads((REPO / "configs" / "runs" / f"{rid}.json").read_text())
            if cfg.get("parent") and not Path(cfg["parent"]).exists() and not (ROOT / "runs" / rid / "checkpoints" / "latest.pt").exists():
                continue          # waiting for parent milestone
            pending.append((rid, cfg))
        if not pending:
            waiting = [r for r in queue if run_status(r).get("status") not in ("done", "failed_nan", "failed")]
            if waiting:
                log(f"blocked: runs {waiting} wait for missing parents"); return
            log("queue drained"); send("Queue drained", f"All runs in {a.queue} finished.\n"); return
        rid, cfg = pending[0]
        why = gpu_gate(caps)
        if why:
            log(f"defer: {why}"); time.sleep(300); continue
        status = chunk(rid, caps, a.chunk_seconds)
        st = run_status(rid)
        if status == "stop":
            log("stopped"); return
        if status in ("done", "failed_nan"):
            finish(rid, cfg, st)
        elif status in ("crashed", "unknown"):
            n = st.get("crashes", 0) + 1
            st["crashes"] = n
            (ROOT / "runs" / rid).mkdir(parents=True, exist_ok=True)
            (ROOT / "runs" / rid / "status.json").write_text(json.dumps(st | {"status": "crashed" if n < 3 else "failed"}))
            if n >= 3:
                log(f"{rid} failed after 3 crashes"); finish(rid, cfg, st | {"status": "failed"})
            time.sleep(30)


if __name__ == "__main__":
    main()
