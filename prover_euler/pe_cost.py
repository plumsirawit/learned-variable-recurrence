"""Cost ledger for pe-* jobs since a start time: GPU-h (elapsed x GPUs) and consumed / allocated core-h.
Usage: pe_cost.py START [JOBNAME_REGEX]   (aggregates only)"""
import re, subprocess, sys, collections
start = sys.argv[1]; rx = re.compile(sys.argv[2] if len(sys.argv) > 2 else r"^pe-")
def secs(s):
    d = 0
    if "-" in s: d, s = s.split("-"); d = int(d)
    p = [float(x) for x in s.split(":")]
    while len(p) < 3: p.insert(0, 0)
    return d * 86400 + p[0] * 3600 + p[1] * 60 + p[2]
out = subprocess.run(["sacct", "-S", start, "-n", "-P", "-o", "jobid,jobname,state,elapsedraw,alloctres,totalcpu"],
                     capture_output=True, text=True).stdout.splitlines()
jobs = collections.defaultdict(lambda: {"name": "", "gpu_h": 0.0, "alloc_core_h": 0.0, "cpu_h": 0.0})
for l in out:
    jid, name, st, el, tres, tc = l.split("|")
    base = jid.split(".")[0]
    if "." not in jid:
        jobs[base]["name"] = name; jobs[base]["state"] = st
        g = re.search(r"gres/gpu=(\d+)", tres); c = re.search(r"cpu=(\d+)", tres)
        jobs[base]["gpu_h"] = int(g.group(1)) * int(el) / 3600 if g else 0.0
        jobs[base]["alloc_core_h"] = int(c.group(1)) * int(el) / 3600 if c else 0.0
    else:
        jobs[base]["cpu_h"] += secs(tc) / 3600 if tc else 0.0
tot = collections.Counter(); by = collections.defaultdict(collections.Counter)
for j in jobs.values():
    if not rx.search(j["name"]): continue
    for k in ("gpu_h", "alloc_core_h", "cpu_h"):
        tot[k] += j[k]; by[j["name"]][k] += j[k]
    by[j["name"]]["jobs"] += 1
for n, c in sorted(by.items()):
    print(n, {k: round(v, 2) for k, v in c.items()})
print("TOTAL", {k: round(v, 2) for k, v in tot.items()})
