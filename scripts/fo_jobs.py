#!/usr/bin/env python3
"""Follow-on job driver for F1-F3 (followons/*_spec.md; director approval e949c1b0). Runs the approved order
  F3 lr grids -> F1 -> F2 training -> F3 main runs (needs the grid selection)
on the given GPUs with SLOTS concurrent runs per GPU. Resume-safe: a run whose result.json exists is skipped.
After every R-LN-inj run, the depth sweep (fo_depth.py) runs in the same slot. No run starts after --no_dispatch.

  fo_jobs.py plan                      # print the job list (no GPU)
  fo_jobs.py run --gpus 0,1,2 --slots 2 --no_dispatch 23:45 [--precision bf16]
  fo_jobs.py summary > fo_summary.json # aggregates only (final dev NLL, depth sweep, skipped, sup, wall time)
Env: LVR_DS (mathlib_ds dir), LVR_RUNS (run root; must contain vocab.json), LVR_PY (python), LVR_LOGS (log dir).
F2's A0 is F1's B (same host type and precision; director rule). F3's AdamW+cosine cell is F1's B / D4-B when the
AdamW grid selects lr 1e-3; otherwise it is trained."""
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

S = Path(__file__).resolve().parent
PY = os.environ.get("LVR_PY", sys.executable)
RUNS = Path(os.environ.get("LVR_RUNS", "/tmp/lvr-spongn/runs_m4"))
LOGS = Path(os.environ.get("LVR_LOGS", str(RUNS / "fo_logs")))
BASE = {"track": "auto", "steps": 30000, "bs": 64, "warmup": 1000, "eval_every": 5000, "goal_max": 1200,
        "device": "cuda", "threads": 2, "lr": 0.001, "compile": True}
ARCH = {"rinj": {"loop": {"pre": 1, "core": 2, "coda": 1, "r": 3, "ln": True}, "pd": "inj"}, "d4": {}}
MUON_GRID, ADAM_GRID = [0.01, 0.02, 0.04], [0.0005, 0.001, 0.002]
SMOKE = os.environ.get("FO_SMOKE") == "1"          # CPU logic test: tiny model, few steps (never for results)
if SMOKE:
    BASE.update(steps=6, eval_every=6, warmup=2, goal_max=128, device="cpu", compile=False, d=64, h=4, ffn=128, bs=8)


def spec(name, arch, seed, **kw):
    return dict(BASE, **ARCH[arch], seed=seed, name=name, **kw)


def grid_jobs():
    out = []
    for arch in ("rinj", "d4"):
        for lr in MUON_GRID:
            out.append(spec(f"fo3g_muon{lr}_{arch}_s1", arch, 1, steps=4 if SMOKE else 10000, optim="muon", muon_lr=lr))
        for lr in ADAM_GRID:
            out.append(spec(f"fo3g_adamw{lr}_{arch}_s1", arch, 1, steps=4 if SMOKE else 10000, lr=lr))
    return out


def f1_jobs():
    out = []
    for seed in (1, 2):
        for arch, arms in (("rinj", ("none", "all", "sum")), ("d4", ("none", "all"))):
            for gl in arms:
                tag = {"none": "B", "all": "Gall", "sum": "Gsum"}[gl]
                out.append(spec(f"fo1_{tag}_{arch}_s{seed}", arch, seed, **({} if gl == "none" else {"goal_loss": gl})))
    return out


def f2_jobs():
    return [spec(f"fo2_A1_rinj_s{s}", "rinj", s, augment={"p": 0.5, "rename": True, "shuffle": True}) for s in (1, 2)]


def final_nll(name):
    p = RUNS / name / "result.json"
    return json.loads(p.read_text())["final"]["dev_nll_char"] if p.exists() else None


def select(arch):
    """Grid winner by final dev NLL (10k steps); ties -> the middle grid value. None until all grid runs exist."""
    res = {}
    for kind, grid in (("muon", MUON_GRID), ("adamw", ADAM_GRID)):
        v = [(final_nll(f"fo3g_{kind}{lr}_{arch}_s1"), lr) for lr in grid]
        if any(x is None for x, _ in v):
            return None
        best = min(x for x, _ in v)
        tied = [lr for x, lr in v if x == best]
        res[kind] = grid[1] if grid[1] in tied else tied[0]
    return res


def f3_jobs():
    out = []
    for arch in ("rinj", "d4"):
        sel = select(arch)
        if sel is None:
            return None
        for seed in (1, 2):
            for opt in ("adamw", "muon"):
                for sch in ("cosine", "warmdown"):
                    if opt == "adamw" and sch == "cosine" and sel["adamw"] == 0.001:
                        continue                                   # = F1 B (shared; same host and precision)
                    kw = {"sched": sch} if sch == "warmdown" else {}
                    if opt == "muon":
                        kw.update(optim="muon", muon_lr=sel["muon"])
                    else:
                        kw.update(lr=sel["adamw"])
                    out.append(spec(f"fo3_{opt}_{sch}_{arch}_s{seed}", arch, seed, **kw))
    return out


def all_jobs():
    j3 = f3_jobs()
    return grid_jobs() + f1_jobs() + f2_jobs() + (j3 or [])


def cmd_for(sp, gpu, precision):
    sp = dict(sp, precision=precision, vram_frac=0.9 / SLOTS)
    log = LOGS / f"{sp['name']}.log"
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="" if SMOKE else str(gpu), OMP_NUM_THREADS="2",
               PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")
    c = f"{PY} {S / 'fo_train.py'} '{json.dumps(sp)}' > {log} 2>&1"
    if sp.get("pd"):
        c += (f" && {PY} {S / 'fo_depth.py'} {RUNS / sp['name']} {RUNS / sp['name'] / 'depth.json'} --device {'cpu' if SMOKE else 'cuda'}"
              f" > {LOGS / (sp['name'] + '_depth.log')} 2>&1")
    return c, env


def run(gpus, slots, no_dispatch, precision):
    global SLOTS
    SLOTS = slots
    LOGS.mkdir(parents=True, exist_ok=True)
    assert (RUNS / "vocab.json").exists(), f"missing {RUNS / 'vocab.json'}"
    stop_at = dt.datetime.combine(dt.date.today(), dt.time.fromisoformat(no_dispatch))
    free = [g for g in gpus for _ in range(slots)]
    live, done_names, started = {}, set(), set()
    while True:
        for n, (p, g) in list(live.items()):
            if p.poll() is not None:
                ok = (RUNS / n / "result.json").exists()
                print(f"{dt.datetime.now():%H:%M:%S} end {n} rc={p.returncode} ok={ok}", flush=True)
                free.append(g); del live[n]; done_names.add(n)
        pending = [j for j in all_jobs() if j["name"] not in started and not (RUNS / j["name"] / "result.json").exists()]
        waiting_f3 = f3_jobs() is None
        if not pending and not live and not waiting_f3:
            print(f"{dt.datetime.now():%H:%M:%S} ALL DONE", flush=True); return 0
        if dt.datetime.now() >= stop_at:
            if not live:
                print(f"{dt.datetime.now():%H:%M:%S} NO-DISPATCH reached; {len(pending)} not started", flush=True)
                return 2
        else:
            while free and pending:
                sp = pending.pop(0); g = free.pop(0); c, env = cmd_for(sp, g, precision)
                live[sp["name"]] = (subprocess.Popen(c, shell=True, env=env), g); started.add(sp["name"])
                print(f"{dt.datetime.now():%H:%M:%S} start {sp['name']} gpu{g}", flush=True)
        time.sleep(20)


def summary():
    out = {}
    for d in sorted(RUNS.glob("fo[123]*")):
        r = d / "result.json"
        if not r.exists():
            continue
        R = json.loads(r.read_text()); f = R["final"]
        rec = {"dev_nll_char": f["dev_nll_char"], "dev_em100": f.get("dev_em100"), "skipped": R.get("skipped"),
               "sup_tac": f.get("sup_tac"), "sup_goal": f.get("sup_goal"), "train_s": R.get("train_s"),
               "precision": R["spec"].get("precision", "bf16"),
               "curve": [(x["step"], x["dev_nll_char"]) for x in map(json.loads, open(d / "log.jsonl"))]}
        if (d / "depth.json").exists():
            rec["nll_by_r"] = json.loads((d / "depth.json").read_text()).get("nll_by_r")
        out[d.name] = rec
    out["_selection"] = {a: select(a) for a in ("rinj", "d4")}
    print(json.dumps(out, indent=1))


SLOTS = 2
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["plan"]:
        for j in all_jobs():
            print(j["name"], json.dumps({k: v for k, v in j.items() if k not in BASE or BASE[k] != v}))
        print("F3 main:", "pending grid selection" if f3_jobs() is None else f"{len(f3_jobs())} runs")
    elif a[:1] == ["run"]:
        kw = dict(zip(a[1::2], a[2::2]))
        sys.exit(run([int(x) for x in kw["--gpus"].split(",")], int(kw.get("--slots", 2)),
                     kw.get("--no_dispatch", "23:45"), kw.get("--precision", "bf16")))
    elif a[:1] == ["summary"]:
        summary()
    else:
        print(__doc__)
