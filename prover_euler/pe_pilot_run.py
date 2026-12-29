"""Open-weight pilot runner: miniF2F Valid (244) at search seed 41 with BFS-Prover-V2-7B in the UNCHANGED
harness (TheoremSearch from the bundle: S3 best-first, 8 expansions, k = 8, 10 s / 1,800 s, cold verifier).
T threads share one GPU-resident policy (pe_pilot_policy.BFSPolicy). Stops starting new searches when the
wall-clock bound is near (the 4-hour pilot window). Private per-item JSONL; aggregates on stdout.
Usage: pe_pilot_run.py BUNDLE MODEL_DIR TARGETS.jsonl ENV_REPO TC_BIN WORKDIR OUT.jsonl THREADS BOUND_S
"""
import json, os, queue, sys, threading, time
bundle, model_dir, targets_p, env_repo, tc, work, out_p, T, bound = sys.argv[1:10]
T, bound = int(T), float(bound)
sys.path.insert(0, os.path.join(bundle, "code/evaldev"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from search import TheoremSearch
from pe_pilot_policy import BFSPolicy

t_start = time.time()
pol = BFSPolicy(model_dir, seed=41)
load_s = round(time.time() - t_start, 1)
targets = [json.loads(l) for l in open(targets_p)]
q = queue.Queue()
for j, t in enumerate(targets):
    q.put((j, t))
lock = threading.Lock()
agg = {"done": 0, "solved": 0, "verified": 0, "vfail": 0, "timeouts": 0, "errors": 0,
       "cum": {1: 0, 2: 0, 4: 0, 8: 0}}
rf = open(out_p, "a"); os.chmod(out_p, 0o600)


def worker(w):
    wd = os.path.join(work, f"w{w}"); os.makedirs(wd, exist_ok=True)
    while True:
        try:
            j, t = q.get_nowait()
        except queue.Empty:
            return
        remaining = bound - (time.time() - t_start)
        if remaining < 300:
            return
        ts = TheoremSearch(pol, env_repo, tc, wd, tag=f"p{j}", max_exp=8, k=8,
                           clock_s=min(1800.0, remaining - 120.0), tac_timeout=10.0)
        res = ts.run(t["text"], sample_seed=41, rel=t["rel"], decl=t["decl"])
        fp = os.path.join(wd, f"found_p{j}.json")
        if os.path.exists(fp):
            res["found"] = json.load(open(fp))                 # private: tactics + verified flag
        res.update(rel=t["rel"], decl=t["decl"], model="BFS-Prover-V2-7B@533d59fc", search_seed=41)
        with lock:
            rf.write(json.dumps(res) + "\n"); rf.flush()
            agg["done"] += 1
            agg["solved"] += res.get("solved_at") is not None
            agg["verified"] += bool(res.get("verified"))
            agg["vfail"] += res.get("verification_failures", 0)
            agg["timeouts"] += res.get("timeouts", 0)
            agg["errors"] += res.get("errors", 0)
            if res.get("verified"):
                for e in (1, 2, 4, 8):
                    agg["cum"][e] += bool(res["cum_solves"].get(e) if isinstance(res["cum_solves"], dict) else False)
            if agg["done"] % 20 == 0:
                print(json.dumps({"progress": agg["done"], "verified": agg["verified"],
                                  "wall_s": round(time.time() - t_start)}), flush=True)


ths = [threading.Thread(target=worker, args=(w,)) for w in range(T)]
for th in ths: th.start()
for th in ths: th.join()
print(json.dumps({"pilot_done": True, "attempted": agg["done"], "of": len(targets), "aggregate": agg,
                  "policy": pol.stats, "model_load_s": load_s, "wall_s": round(time.time() - t_start, 1)}), flush=True)
