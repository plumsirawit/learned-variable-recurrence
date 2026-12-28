"""Probe: for the first N shape-ok C1 targets (rank order), check that the UNCHANGED bundle mktemp + driver
reach an initial goal state, and that the unmodified file (sorry) elaborates. Aggregates only."""
import json, os, sys, time, collections
bundle, env_repo, tc, targets, work, n = sys.argv[1:7]; n = int(n)
status_out = sys.argv[7] if len(sys.argv) > 7 else None; ST = {}
sys.path.insert(0, os.path.join(bundle, "code/evaldev"))
from driver_py import Driver
from mktemp import write_temp
os.makedirs(work, exist_ok=True)
allrows = [json.loads(l) for l in open(targets)]
for r in allrows:
    if not r["eligible"]: ST[r["rank"]] = "shape_ineligible"
rows = [r for r in allrows if r["eligible"]][:n]
C = collections.Counter(); ts = []
for j, r in enumerate(rows):
    tf, cf, rf = (os.path.join(work, f"{x}_{j}") for x in ("t.lean", "c.fifo", "r.fifo"))
    try:
        write_temp(tf, r["text"], cf, rf)
    except ValueError as e:
        C["mktemp_reject"] += 1; ST[r["rank"]] = "mktemp_reject"; open(os.path.join(work, f"reject_{j}.txt"), "w").write(str(e) + "\n" + r["rel"]); continue
    d = Driver(env_repo, tc, tf, cf, rf, tac_timeout=10.0, stderr_path=os.path.join(work, f"err_{j}.log"))
    t0 = time.time(); d.start(); g = d.initial(900.0); ts.append(time.time() - t0)
    C["initial_state" if g else "no_initial_state"] += 1
    ST[r["rank"]] = "eligible" if g else "no_initial_state"
    if not g:
        import shutil; shutil.copy(tf, os.path.join(work, f"fail_{j}.lean"))
    try: d.end(10.0)
    except Exception: pass
    d.close()
if status_out:
    json.dump({str(k): v for k, v in sorted(ST.items())}, open(status_out, "w")); os.chmod(status_out, 0o600)
print(dict(C), "startup_s median", sorted(ts)[len(ts)//2] if ts else None, "max", max(ts) if ts else None)
