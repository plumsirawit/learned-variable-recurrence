#!/usr/bin/env python3
"""M0 throughput test: tactic applications per second per REPL process, and parallel scaling.
Each worker: start a Repl, then repeatedly state a random commutative-group goal and apply random rw tactics
(some fail, as in search). Usage: lean_throughput.py <procs> <seconds>"""
import json
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.lean_repl import Repl  # noqa: E402

TACS = ["rw [mul_comm {x}]", "rw [mul_comm {x} {y}]", "rw [mul_assoc]", "rw [← mul_assoc]", "rw [mul_left_comm {x}]"]


def worker(args):
    wid, secs = args
    rng = random.Random(wid)
    t0 = time.time(); r = Repl(); t_start = time.time() - t0
    n_tac = n_ok = n_goal = 0; lat = []
    t1 = time.time()
    while time.time() - t1 < secs:
        vs = "abcd"
        lhs = " * ".join(rng.sample(vs, 4)); rhs = " * ".join(rng.sample(vs, 4))
        ps, _ = r.start_goal(f"example (G : Type) [CommGroup G] (a b c d : G) : {lhs} = {rhs}")
        n_goal += 1
        if ps is None:
            continue
        for _ in range(8):
            t = rng.choice(TACS).format(x=rng.choice(vs), y=rng.choice(vs))
            ta = time.time(); res = r.tactic(ps, t); lat.append(time.time() - ta)
            n_tac += 1
            if "error" not in res:
                n_ok += 1; ps = res["proofState"]
    rss = int(open(f"/proc/{r.p.pid}/status").read().split("VmRSS:")[1].split()[0]) // 1024 if r.p else 0
    r.close()
    return {"start_s": t_start, "tactics": n_tac, "ok": n_ok, "goals": n_goal, "secs": time.time() - t1,
            "lat_med_ms": 1000 * sorted(lat)[len(lat) // 2] if lat else None, "rss_nice_wrapper_mb": rss}


if __name__ == "__main__":
    procs, secs = int(sys.argv[1]), float(sys.argv[2])
    with mp.Pool(procs) as p:
        res = p.map(worker, [(i, secs) for i in range(procs)])
    tot = sum(x["tactics"] for x in res); dur = max(x["secs"] for x in res)
    out = {"procs": procs, "tactics_per_s_total": round(tot / dur, 1), "tactics_per_s_per_proc": round(tot / dur / procs, 1),
           "ok_frac": round(sum(x["ok"] for x in res) / max(tot, 1), 3),
           "goals_per_s_total": round(sum(x["goals"] for x in res) / dur, 1),
           "start_s_mean": round(sum(x["start_s"] for x in res) / procs, 1),
           "lat_med_ms": round(sorted(x["lat_med_ms"] for x in res)[procs // 2], 1)}
    print(json.dumps(out))
