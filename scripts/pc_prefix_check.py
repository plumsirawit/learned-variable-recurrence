#!/usr/bin/env python3
"""Programme C: check that seeded S3 search at budget B is an exact prefix of the same search at a larger budget.
For each theorem in runs e8/e16/e32 (scripts/pc_prefix_test.sh): the ordered event list (Lean call seq, parent goal,
tactic, outcome) of the smaller run must equal the prefix of the larger run's list, and solved-at-exp must agree
(solved within B in the larger run <=> solved in the smaller run, same proof)."""
import glob, json, sys, zlib
from pathlib import Path
D = Path("/tmp/lvr-spongn/runs_b2/pc_prefix")
def rows(p):
    data = open(p, "rb").read(); buf = b""
    while data:
        d = zlib.decompressobj(31)
        try: buf += d.decompress(data)
        except zlib.error: break
        data = d.unused_data
    return [json.loads(l) for l in buf.split(b"\n") if l.strip()]
def load(E):
    res = {(r["file"], r["decl_line"]): r for f in glob.glob(str(D / f"e{E}/results_*.jsonl")) for r in map(json.loads, open(f))}
    tr = {}
    for f in glob.glob(str(D / f"e{E}/trees_*.jsonl.gz")):
        for t in rows(f):
            nodes = {x["id"]: x for x in t["nodes"]}; ev = []
            for x in t["nodes"]:
                if x["parent"] is not None: ev.append((x["seq"], nodes[x["parent"]]["goal"], x["tac"], "node"))
            for x in t.get("fails", []): ev.append((x["seq"], nodes[x["node"]]["goal"], x["tac"], "fail"))
            for x in t.get("others", []): ev.append((x["seq"], nodes[x["node"]]["goal"], x["tac"], x.get("kind")))
            if t.get("closer"): ev.append((t["closer"]["seq"], nodes[t["closer"]["parent"]]["goal"], t["closer"]["tac"], "closer"))
            tr[(t["file"], t["decl_line"])] = sorted(ev)
    return res, tr
R = {E: load(E) for E in (8, 16, 32)}
out = {}
for a, b in ((8, 16), (8, 32), (16, 32)):
    ra, ta = R[a]; rb, tb = R[b]
    keys = sorted(set(ra) & set(rb) & set(ta) & set(tb))
    ev_ok = sol_ok = 0; bad = []
    for k in keys:
        ea, eb = ta[k], tb[k]
        if ra[k]["solved"]:
            same = eb[:len(ea)] == ea and rb[k]["solved"] and rb[k]["proof"] == ra[k]["proof"] and rb[k]["exp"] == ra[k]["exp"]
        else:
            same = eb[:len(ea)] == ea and not (rb[k]["solved"] and rb[k]["exp"] <= a)
        ev_ok += eb[:len(ea)] == ea
        sol_ok += same
        if not same: bad.append({"exp_a": ra[k]["exp"], "exp_b": rb[k]["exp"], "solved": (ra[k]["solved"], rb[k]["solved"]), "n_ev": (len(ea), len(eb))})
    out[f"{a}->{b}"] = {"theorems": len(keys), "event_prefix_identical": ev_ok, "outcome_identical": sol_ok, "mismatches": bad[:5]}
print(json.dumps(out, indent=1))
Path(sys.argv[1] if len(sys.argv) > 1 else "/dev/null").write_text(json.dumps(out, indent=1) + "\n")
