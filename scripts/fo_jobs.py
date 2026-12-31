#!/usr/bin/env python3
"""Follow-on job driver for F1-F3 (followons/*_spec.md; director approval e949c1b0). Runs the approved order
  F3 lr grids -> F1 -> F2 training -> F3 main runs (needs the grid selection)
as static per-card queues (RUNS/fo_queues/queue_card<g>.jsonl: item, gpu, seed, steps, keys, output path, expected
GPU-h), SLOTS items at a time per card. Resume-safe: finished items (result.json / depth.json) are skipped. Every
R-LN-inj run is followed by its depth-sweep item on the same card. Nothing is dispatched at or after --no_dispatch;
at --hard_stop live items are terminated and reported unfinished. An item that ends without its output is reported
FAILED and is never re-dispatched within the same invocation (rev 3); a retry needs a new, explicit `run` call.

  fo_jobs.py plan --gpus 0,1,2         # write + print the static per-card queues (no GPU)
  fo_jobs.py run --gpus 0,1,2 --slots 2 --no_dispatch 23:45 --hard_stop 23:55 [--precision bf16] [--only p1,p2,...]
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
ONLY = ()                                          # rev 4: `run --only p1,p2,...` ordered prefix filter
DRAIN_KILL_S, SETTLE_S = 60, 15                    # rev 4: slot drain (SIGKILL leftovers after 60 s) + settle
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


# expected GPU-h per job on one card alone (4090-equivalent; Programme D measured 0.95 GPU-h for R-LN-inj 30k steps;
# D4, 10k-step grids and Muon overhead are scaled estimates, unmeasured). With 2 slots per card expect ~1.3-1.6x wall.
def expected_h(name):
    if name.endswith(":depth"):
        return 0.05
    r = "_rinj_" in name
    if name.startswith("fo3g_"):
        h = 0.32 if r else 0.17
    else:
        h = 0.95 if r else 0.5
    return round(h * (1.1 if "muon" in name else 1.0), 3)


def f3_names():
    return [f"fo3_{o}_{s}_{a}_s{seed}" for a in ("rinj", "d4") for seed in (1, 2) for o in ("adamw", "muon")
            for s in ("cosine", "warmdown")]


def phases():
    """Approved order; every analysed R-LN-inj run (not the lr grids) is followed by its depth sweep item '<name>:depth'."""
    ph = [[j["name"] for j in grid_jobs()], [j["name"] for j in f1_jobs()], [j["name"] for j in f2_jobs()], f3_names()]
    return [[x for n in p for x in ([n, n + ":depth"] if "_rinj_" in n and not n.startswith("fo3g_") else [n])]
            for p in ph]                                    # lr-grid runs get no depth sweep (selection only)


def make_queues(ncards):
    """Static per-card queues: within each phase, longest job first onto the least-loaded card (a depth item stays
    on its run's card, right after it). Returns {card_index: [items]}."""
    q = {c: [] for c in range(ncards)}; load = [0.0] * ncards
    for p in phases():
        runs = [n for n in p if not n.endswith(":depth")]
        for n in sorted(runs, key=lambda n: -expected_h(n)):
            c = min(range(ncards), key=lambda i: load[i])
            q[c].append(n); load[c] += expected_h(n)
            if n + ":depth" in p:
                q[c].append(n + ":depth"); load[c] += expected_h(n + ":depth")
    return q


def write_queues(gpus, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    q = make_queues(len(gpus)); total = {}
    for c, items in q.items():
        with open(outdir / f"queue_card{gpus[c]}.jsonl", "w") as f:
            for n in items:
                base = n.split(":")[0]; sp = next((j for j in all_jobs() if j["name"] == base), None)
                rec = {"item": n, "gpu": gpus[c], "expected_gpu_h": expected_h(n),
                       "out": str(RUNS / base / ("depth.json" if n.endswith(":depth") else "result.json"))}
                if sp and not n.endswith(":depth"):
                    rec.update(seed=sp["seed"], steps=sp["steps"],
                               keys={k: v for k, v in sp.items() if k not in BASE or BASE[k] != v})
                elif base.startswith("fo3_"):
                    rec["note"] = "spec resolved at dispatch from the grid selection (dropped if it equals F1 B)"
                f.write(json.dumps(rec) + "\n")
        total[gpus[c]] = round(sum(expected_h(n) for n in items), 2)
    return q, total


def spec_of(name):
    base = name.split(":")[0]
    if base.startswith("fo3_") and f3_jobs() is None:
        return "WAIT"
    return next((j for j in all_jobs() if j["name"] == base), None)       # None: F3 cell shared with F1 B -> skip


def cmd_for(item, sp, gpu, precision, slots):
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="" if SMOKE else str(gpu), OMP_NUM_THREADS="2",
               PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True")
    if item.endswith(":depth"):
        n = sp["name"]
        return (f"{PY} {S / 'fo_depth.py'} {RUNS / n} {RUNS / n / 'depth.json'} --device {'cpu' if SMOKE else 'cuda'}"
                f" > {LOGS / (n + '_depth.log')} 2>&1"), env
    if SMOKE and sp["name"] in os.environ.get("FO_SMOKE_FAIL", "").split(","):
        return "exit 1", env                                   # smoke-only failure injection (never for results)
    if SMOKE and sp["name"] in os.environ.get("FO_SMOKE_LINGER", "").split(","):   # smoke-only: a forked child keeps
        return (f"{PY} -c 'import os,sys,time; sys.exit(1) if os.fork() else (time.sleep(25), os._exit(0))'"
                f" > {LOGS / (sp['name'] + '.log')} 2>&1"), env    # the inherited fds 25 s after the run "fails"
    sp = dict(sp, precision=precision, vram_frac=0.9 / slots)
    return f"{PY} {S / 'fo_train.py'} '{json.dumps(sp)}' > {LOGS / (sp['name'] + '.log')} 2>&1", env


def done(item):
    n = item.split(":")[0]
    return (RUNS / n / ("depth.json" if item.endswith(":depth") else "result.json")).exists()


def run(gpus, slots, no_dispatch, hard_stop, precision):
    """Each card runs its own static queue (queue_card<g>.jsonl, written on first start) in order, `slots` at a time.
    A depth item starts only after its run's result exists. Nothing (runs or sweeps) is dispatched at or after
    no_dispatch; at hard_stop every live item is terminated (SIGTERM to its process group) and reported unfinished."""
    import signal
    LOGS.mkdir(parents=True, exist_ok=True)
    assert (RUNS / "vocab.json").exists(), f"missing {RUNS / 'vocab.json'}"
    today = dt.date.today()
    nd = dt.datetime.combine(today, dt.time.fromisoformat(no_dispatch))
    hs = dt.datetime.combine(today, dt.time.fromisoformat(hard_stop))
    qdir = RUNS / "fo_queues"
    if not all((qdir / f"queue_card{g}.jsonl").exists() for g in gpus):
        _, tot = write_queues(gpus, qdir)
        print(f"{dt.datetime.now():%H:%M:%S} queues written to {qdir}; expected GPU-h per card {tot}", flush=True)
    queues = {g: [json.loads(l)["item"] for l in open(qdir / f"queue_card{g}.jsonl")] for g in gpus}
    if ONLY:   # rev 4: --only p1,p2,... restricts dispatch to items whose names start with one of the prefixes. Items
        # come from ALL queue files; priority = index of the first matching prefix, then queue order. All given --gpus
        # share this one list, so the next item goes to whichever card has a free slot. Every other item is ignored.
        allq = [json.loads(l)["item"] for f in sorted(qdir.glob("queue_card*.jsonl")) for l in open(f)]
        rank = lambda it: next((i for i, p in enumerate(ONLY) if it.startswith(p)), None)
        sel = sorted((it for it in allq if rank(it) is not None), key=lambda it: (rank(it), allq.index(it)))
        shared = [it for it in sel if not done(it)]
        queues = {g: shared for g in gpus}
        print(f"{dt.datetime.now():%H:%M:%S} --only {ONLY}: {len(sel)} items, {len(shared)} without output, in order: "
              f"{shared}", flush=True)
    live = {}                                                  # item -> (Popen, gpu)
    draining, gone = {}, {}                                    # rev 4: ended items whose slot is not yet free
    failed = []                                                # ended without output: no retry in this invocation
    say = lambda m: print(f"{dt.datetime.now():%H:%M:%S} {m}", flush=True)
    while True:
        now = dt.datetime.now()
        for it, (p, g) in list(live.items()):
            if p.poll() is not None:
                ok = done(it); say(f"end {it} gpu{g} rc={p.returncode} ok={ok}"); del live[it]
                draining[it] = (p.pid, g, time.time(), False)  # rev 4: the slot stays taken until the group is gone
                if not ok:
                    failed.append(it); say(f"FAILED {it} (no output; not retried in this invocation)")
        for it, (pg, g, t0, killed) in list(draining.items()):  # rev 4 (code-70 fix): wait for every process of the
            try:                                               # item's group (e.g. forked compile workers holding an
                os.killpg(pg, 0)                               # inherited slot lock) to exit, then settle
                if time.time() - t0 > DRAIN_KILL_S and not killed:
                    os.killpg(pg, signal.SIGKILL); draining[it] = (pg, g, t0, True)
                    say(f"drain: SIGKILL leftover processes of {it} gpu{g} ({DRAIN_KILL_S} s after its end)")
            except ProcessLookupError:
                if pg not in gone:
                    gone[pg] = time.time()
                if time.time() - gone[pg] >= SETTLE_S:
                    del draining[it]; say(f"slot released: {it} gpu{g}")
        if now >= hs and live:
            for it, (p, g) in live.items():
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                say(f"HARD STOP: SIGTERM {it} gpu{g} (unfinished)")
            t_end = time.time() + 30                            # wait for each process group to drain, then SIGKILL
            for it, (p, g) in live.items():
                while time.time() < t_end:
                    p.poll()                                    # reap the shell: a zombie still counts in the group
                    try:
                        os.killpg(p.pid, 0); time.sleep(1)
                    except ProcessLookupError:
                        break
                else:
                    try:
                        os.killpg(p.pid, signal.SIGKILL); say(f"HARD STOP: SIGKILL {it} (did not exit in 30 s)")
                    except ProcessLookupError:
                        pass
            failed.extend(live); live.clear(); draining.clear()
        remaining = {g: [it for it in queues[g] if not done(it) and it not in live and it not in failed] for g in gpus}
        if not any(remaining.values()) and not live and not draining:
            if failed:
                say(f"DONE WITH FAILURES: {failed}"); return 3
            say("ALL DONE"); return 0
        if now >= nd:
            if not live and not draining:
                left = list(dict.fromkeys(it for g in gpus for it in remaining[g]))
                say(f"NO-DISPATCH reached; not started: {left}; failed or unfinished: {failed}"); return 2
        else:
            for g in gpus:
                nlive = sum(1 for _, (_, gg) in live.items() if gg == g) + sum(1 for v in draining.values() if v[1] == g)
                for it in remaining[g]:
                    if nlive >= slots:
                        break
                    if it in live or it not in queues[g]:
                        continue                               # rev 4 --only: taken or skipped by another card
                    sp = spec_of(it)
                    if sp == "WAIT":
                        if any(f.startswith("fo3g_") for f in failed):
                            say(f"skip {it} (F3 grid incomplete: a grid run failed)"); queues[g].remove(it); continue
                        break                                  # F3 main needs the grid selection: keep queue order
                    if sp is None:
                        say(f"skip {it} (shared with F1 B)"); queues[g].remove(it); continue
                    if it.endswith(":depth") and not done(it.split(":")[0]):
                        if it.split(":")[0] in live:
                            continue                           # its run is still training; later items may start
                        say(f"skip {it} (run has no result)"); queues[g].remove(it); continue
                    c, env = cmd_for(it, sp, g, precision, slots)
                    live[it] = (subprocess.Popen(c, shell=True, env=env, start_new_session=True), g); nlive += 1
                    say(f"start {it} gpu{g} expected {expected_h(it)} GPU-h")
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


if __name__ == "__main__":
    a = sys.argv[1:]
    kw = dict(zip(a[1::2], a[2::2]))
    gpus = [int(x) for x in kw.get("--gpus", "0,1,2").split(",")]
    if a[:1] == ["plan"]:
        q, tot = write_queues(gpus, Path(kw.get("--outdir", str(RUNS / "fo_queues"))))
        for g in gpus:
            print(f"card {g}: expected {tot[g]} GPU-h:", " ".join(q[gpus.index(g)]))
        print("F3 main:", "pending grid selection" if f3_jobs() is None else f"{len(f3_jobs())} runs")
    elif a[:1] == ["run"]:
        ONLY = tuple(x for x in kw.get("--only", "").split(",") if x)
        sys.exit(run(gpus, int(kw.get("--slots", 2)), kw.get("--no_dispatch", "23:45"), kw.get("--hard_stop", "23:55"),
                     kw.get("--precision", "bf16")))
    elif a[:1] == ["summary"]:
        summary()
    else:
        print(__doc__)
