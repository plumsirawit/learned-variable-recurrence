"""C1b self pairs (frozen prereg 13228254 §3.3-3.4) for one parent and round (Prover-Euler; private outputs, mode 600).

1. Adaptive filter: per target, count verified searches over its A attempts; keep iff 1 <= verified <= floor(0.75 A).
2. For every verified search of a kept target, take the (goal state, tactic) pairs of EVERY closed subgoal in that
   search's tree, from the transitions pe_search.py --trace recorded (the bundle driver's own Meta.ppGoal goal lists,
   i.e. the training rendering; no replay). Closed subgoal: a state s = [g, *R] whose main goal g is closed, i.e. the
   recorded transitions lead from s to the state R (or to the REPL's close "C" when R is empty) through states that
   keep R as a proper suffix. Its pairs are all transitions on any such path (alternative closing branches included).
   Searches that did not verify contribute nothing (closed subgoals of unsolved searches are not used).
3. Deduplicate identical (goals, tactic) pairs across attempts and branches; round 2 = union with round 1's file.
Aggregates on stdout (JSON); per-item data only in OUT.
Usage: pe_c1b_pairs.py --attempts A --out OUT.jsonl [--union PREV.jsonl] RESULTS.jsonl [...]
"""
import argparse, collections, json, os

ap = argparse.ArgumentParser()
ap.add_argument("--attempts", type=int, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--union", default=None)
ap.add_argument("results", nargs="+")
A = ap.parse_args()
HI = (3 * A.attempts) // 4
STATED = ("have", "suffices", "obtain")


def closed_edges(tr):
    """Indices of transitions that lie on a path closing the main goal of some recorded state."""
    G = {i: s for i, s in enumerate(tr["states"])}
    G[-1] = []                                                    # the REPL's "C": no goals left
    E = [tuple(e) for e in tr["edges"]]
    out_e = collections.defaultdict(list)
    for j, (u, t, st, v) in enumerate(E):
        out_e[u].append((j, v))
    good = set()
    for s, gs in G.items():
        if s == -1 or not gs:
            continue
        tail = gs[1:]; n = len(tail)
        target = [x for x, g in G.items() if g == tail]
        if not target:
            continue
        tset = set(target)

        def inside(x):
            g = G[x]
            return len(g) > n and g[len(g) - n:] == tail
        fwd, stack = {s}, [s]                                     # forward reach through admissible states
        while stack:
            x = stack.pop()
            for j, y in out_e[x]:
                if y not in tset and inside(y) and y not in fwd:
                    fwd.add(y); stack.append(y)
        can = set()                                               # states in fwd that reach the target
        changed = True
        while changed:
            changed = False
            for x in fwd:
                if x in can:
                    continue
                if any(y in tset or y in can for _, y in out_e[x]):
                    can.add(x); changed = True
        for x in can:
            for j, y in out_e[x]:
                if y in tset or y in can:
                    good.add(j)
    return E, G, good


C = collections.Counter()
by_target = collections.defaultdict(list)
for f in A.results:
    for l in open(f):
        r = json.loads(l)
        by_target[(r["rel"], r["decl"])].append(r)
pairs, seen, src_final = [], set(), {}
if A.union:
    for l in open(A.union):
        p = json.loads(l); k = json.dumps([p["g"], p["t"]], ensure_ascii=False)
        if k not in seen:
            seen.add(k); pairs.append(p)
    C["union_prev_pairs"] = len(pairs)
for key, rs in sorted(by_target.items()):
    C["targets"] += 1
    C["searches"] += len(rs)
    C[f"targets_with_{len(rs)}_attempts"] += 1
    nv = sum(bool(r.get("verified")) for r in rs)
    C["verified_searches"] += nv
    C["solved_searches"] += sum(r.get("solved_at") is not None for r in rs)
    C["verification_failures"] += sum(r.get("solved_at") is not None and not r.get("verified") for r in rs)
    C["targets_solved_any"] += nv > 0
    if not 1 <= nv <= HI:
        C["dropped_0" if nv == 0 else "dropped_above_hi"] += 1
        continue
    C["kept_targets"] += 1
    for r in rs:
        if not r.get("verified"):
            continue
        tr = r.get("trace")
        if not tr:
            C["verified_without_trace"] += 1; continue
        E, G, good = closed_edges(tr)
        # the final path: follow the found tactics from the root (state 0) through recorded transitions
        fin, x = set(), 0
        for tac in r["found"]["tactics"]:
            nxt = [(j, v) for j, (u, t, st, v) in enumerate(E) if u == x and t == tac]
            if not nxt:
                C["final_path_unmatched"] += 1; break
            j, x = nxt[0]; fin.add(j)
        else:
            C["final_path_matched"] += x == -1
        if not fin <= good:
            C["final_path_not_all_closed"] += 1
        C["proofs"] += 1
        C["closed_transitions"] += len(good)
        for j in sorted(good):
            u, t, st, v = E[j]
            g = G[u]
            k = json.dumps([g, t], ensure_ascii=False)
            if k in seen:
                C["dup_pairs"] += 1
                src_final[k] = src_final.get(k, False) or j in fin
                continue
            seen.add(k); pairs.append({"g": g, "t": t}); src_final[k] = j in fin
with open(A.out, "w") as f:
    for p in pairs:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")
os.chmod(A.out, 0o600)
new = [p for p in pairs if json.dumps([p["g"], p["t"]], ensure_ascii=False) in src_final]
C["pairs_total"] = len(pairs)
C["pairs_this_round_new"] = len(new)
C["pairs_new_nonfinal_only"] = sum(not src_final[json.dumps([p["g"], p["t"]], ensure_ascii=False)] for p in new)
C["pairs_stated_prop"] = sum(p["t"].lstrip().startswith(STATED) for p in pairs)
C["attempts"] = A.attempts; C["keep_hi"] = HI
print(json.dumps(dict(sorted(C.items()))))
