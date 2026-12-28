"""C1 self-training pairs (prereg §3.3-3.4) for one parent and round (Prover-Euler; private outputs, mode 600).

1. Adaptive filter: per target, count verified proofs over the A = 4 attempts of this round
   (search seeds 101-104 in round 1, 105-108 in round 2); keep the target iff verified in 1, 2 or 3 of 4.
2. For each verified proof of a kept target, replay its tactics in the UNCHANGED bundle driver
   (mktemp + driver_py, the same Meta.ppGoal rendering the search used) and record
   (goals before step i, tactic i) for every step. Goals are a list; prep.py's encoding later joins them
   with a newline and keeps the last 1,200 characters, exactly as in training.
3. De-duplicate identical (goals, tactic) pairs across attempts. Round 2: union with the round-1 file.
Aggregates on stdout; per-item data only in the private outputs.
Usage: pe_c1_pairs.py BUNDLE ENV_REPO TOOLCHAIN_BIN TARGETS.jsonl WORKDIR OUT.jsonl RESULTS.jsonl [...]
       [--union PREV.jsonl]
"""
import collections, json, os, sys
args = sys.argv[1:]
union = None
if "--union" in args:
    i = args.index("--union"); union = args[i + 1]; del args[i:i + 2]
bundle, env_repo, tc, targets_p, work, out_p = args[:6]
res_files = args[6:]
sys.path.insert(0, os.path.join(bundle, "code/evaldev"))
from driver_py import Driver
from mktemp import write_temp

targets = {t["rel"] + "::" + t["decl"]: t for t in (json.loads(l) for l in open(targets_p)) if t.get("eligible", True)}
by_target = collections.defaultdict(list)
for f in res_files:
    for l in open(f):
        r = json.loads(l)
        by_target[r["rel"] + "::" + r.get("decl", "")].append(r)
os.makedirs(work, exist_ok=True)
C = collections.Counter()
pairs, seen = [], set()
if union:
    for l in open(union):
        p = json.loads(l); k = json.dumps([p["g"], p["t"]])
        if k not in seen:
            seen.add(k); pairs.append(p)
    C["union_prev_pairs"] = len(pairs)
for key, rs in sorted(by_target.items()):
    nv = sum(bool(r.get("verified")) for r in rs)
    C[f"attempts_{len(rs)}"] += 1
    if not 1 <= nv <= 3:
        C["dropped_0of4" if nv == 0 else "dropped_4of4"] += 1
        continue
    C["kept_targets"] += 1
    t = targets[key]
    for j, r in enumerate(x for x in rs if x.get("verified")):
        tacs = r["found"]["tactics"]
        tf, cf, rf = (os.path.join(work, f"{n}_{C['replays']}") for n in ("t.lean", "c.fifo", "r.fifo"))
        write_temp(tf, t["text"], cf, rf)
        d = Driver(env_repo, tc, tf, cf, rf, tac_timeout=10.0, stderr_path=os.path.join(work, "err.log"))
        d.start(); goals = d.initial(900.0); C["replays"] += 1
        ok, steps = goals is not None, []
        for tac in tacs if ok else []:
            steps.append((list(goals), tac))
            st, g2 = d.tactic(tac)
            if st == "C":
                break
            if st != "O":
                ok = False; break
            goals = g2
        else:
            ok = False  # tactics exhausted without a close
        try:
            d.end(10.0)
        except Exception:
            pass
        d.close()
        if not ok or len(steps) != len(tacs):
            C["replay_mismatch"] += 1
            continue
        C["proofs"] += 1
        C["proof_steps"] += len(steps)
        C["stated_prop_step_proofs"] += any(s.lstrip().startswith(("have", "suffices", "obtain")) for _, s in steps)
        for g, tac in steps:
            k = json.dumps([g, tac])
            if k in seen:
                C["dup_pairs"] += 1; continue
            seen.add(k); pairs.append({"g": g, "t": tac})
with open(out_p, "w") as f:
    for p in pairs:
        f.write(json.dumps(p) + "\n")
os.chmod(out_p, 0o600)
C["pairs_total"] = len(pairs)
print(json.dumps(dict(sorted(C.items()))))
