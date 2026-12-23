#!/usr/bin/env python3
"""B2: build training files for every Phase I arm from collection runs (scripts/b2_collect.sh), so arms differ by
objective and label use, not by acquisition. Usage: b2_extract.py OUT_DIR SYM_DIR[,SYM_DIR...] COLLECT_DIR [COLLECT_DIR ...]

Outputs (jsonl.gz) in OUT_DIR:
  ei.jsonl.gz        shortest full-file-verified proof per theorem (over all collection seeds), as (goal, tactic) steps;
                     field sym = the theorem is solved by the symbolic control (portfolio + grind)
  pos.jsonl.gz       states on verified proofs: {goal, positives[]} = distinct next tactics over all verified proofs
                     through that exact goal (all seeds), plus REPL-completed alternative closers at closing states
  app.jsonl.gz       Lean-labelled applicability: executed candidates from the trees (child / duplicate / closer = 1,
                     error = 0), capped per tree
  val.jsonl.gz       states with remaining-distance labels: d_traj (steps left on the proof the state came from) and
                     d_min (min over all verified proofs and alternative closers through that goal); states from
                     unsolved trees get 99 for both (no proof found within budget)
  stats.json         counts and agreement checks
"""
import glob, gzip, json, random, sys, zlib
from collections import defaultdict
from pathlib import Path


def gz_rows(path):
    """Multi-member gzip, tolerant of a truncated last member (append-safe dumps)."""
    data = open(path, "rb").read(); buf = b""
    while data:
        d = zlib.decompressobj(31)
        try:
            buf += d.decompress(data)
        except zlib.error:
            break
        data = d.unused_data
    for l in buf.split(b"\n"):
        if l.strip():
            try:
                yield json.loads(l)
            except json.JSONDecodeError:
                pass


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    sym_dirs = [Path(p) for p in sys.argv[2].split(",")]; cdirs = [Path(p) for p in sys.argv[3:]]
    sym = {(r["file"], r["decl_line"]) for d in sym_dirs for f in glob.glob(str(d / "results_*.jsonl")) for r in map(json.loads, open(f))
           if r.get("verified")}
    rng = random.Random(0)
    proofs = defaultdict(list)            # theorem -> [(steps[(goal, tac)], alt_closers, closing_goal)]
    unsolved_states = []
    app = []
    st = {"theorems": set(), "solved_repl": 0, "verified": 0, "runs": len(cdirs)}
    for cd in cdirs:
        res = {(r["file"], r["decl_line"]): r for f in glob.glob(str(cd / "results_*.jsonl")) for r in map(json.loads, open(f))}
        for f in glob.glob(str(cd / "trees_*.jsonl.gz")):
            for t in gz_rows(f):
                key = (t["file"], t["decl_line"]); r = res.get(key)
                if r is None:
                    continue
                st["theorems"].add(key)
                for n in t.get("nodes", []):    # search joins goals with a blank line; training (and the human
                    n["goal"] = n["goal"].replace("\n\n", "\n")   # corpus) with one newline. Exact: no goal has a blank line.
                nodes = {n["id"]: n for n in t.get("nodes", [])}
                # applicability labels
                pos_l, neg_l = [], []
                for n in nodes.values():
                    if n["parent"] is not None:
                        pos_l.append((nodes[n["parent"]]["goal"], n["tac"]))
                for o in t.get("others", []):
                    if o.get("kind") == "dup" and o["node"] in nodes:
                        pos_l.append((nodes[o["node"]]["goal"], o["tac"]))
                for x in t.get("fails", []):
                    if x["node"] in nodes:
                        neg_l.append((nodes[x["node"]]["goal"], x["tac"]))
                if t.get("closer") and t["closer"]["parent"] in nodes:
                    pos_l.append((nodes[t["closer"]["parent"]]["goal"], t["closer"]["tac"]))
                rng.shuffle(neg_l)
                app += [{"goal": g, "tactic": a, "applies": 1} for g, a in pos_l]
                app += [{"goal": g, "tactic": a, "applies": 0} for g, a in neg_l[:max(4, 2 * len(pos_l))]]
                if r["solved"]:
                    st["solved_repl"] += 1
                if not (r.get("verified") and t.get("closer")):
                    exp_nodes = [n for n in nodes.values() if n.get("expanded")]
                    for n in rng.sample(exp_nodes, min(3, len(exp_nodes))):
                        unsolved_states.append(n["goal"])
                    continue
                st["verified"] += 1
                chain = []; nid = t["closer"]["parent"]
                while nid is not None:
                    chain.append(nodes[nid]); nid = nodes[nid]["parent"]
                chain.reverse()
                steps = [(chain[i]["goal"], chain[i + 1]["tac"]) for i in range(len(chain) - 1)]
                steps.append((chain[-1]["goal"], t["closer"]["tac"]))
                assert [a for _, a in steps] == r["proof"], (key, r["proof"])
                proofs[key].append((steps, [a["tac"] for a in r.get("alt_closers", [])], chain[-1]["goal"]))
    # EI: shortest verified proof per theorem
    ei = []
    for key, ps in proofs.items():
        steps = min(ps, key=lambda p: len(p[0]))[0]
        ei += [{"goal": g, "tactic": a, "file": key[0], "decl": key[1], "sym": key in sym} for g, a in steps]
    # positives and distances per exact goal
    nxt = defaultdict(set); dmin = defaultdict(lambda: 99); traj = []
    for key, ps in proofs.items():
        for steps, alts, cg in ps:
            L = len(steps)
            for i, (g, a) in enumerate(steps):
                nxt[g].add(a); dmin[g] = min(dmin[g], L - i); traj.append((g, L - i))
            for a in alts:
                nxt[cg].add(a); dmin[cg] = 1
    # Human proofs are verified too: where a collected state equals a human training state exactly, the human tactic
    # joins the positive set (22 Dec, after the pilot: found-only sets rarely have >= 2 members).
    H = defaultdict(set)
    for l in gzip.open("/tmp/lvr-spongn/mathlib_ds/train.jsonl.gz", "rt"):
        r = json.loads(l)
        if r["goal"] in nxt:
            H[r["goal"]].add(r["tactic"].strip())
    pos = [{"goal": g, "positives": sorted(v | H.get(g, set())), "n_found": len(v), "n_human": len(H.get(g, set())),
            "found_new": len(v - H.get(g, set()))} for g, v in nxt.items()]
    val = [{"goal": g, "d_traj": d, "d_min": dmin[g]} for g, d in traj]
    val += [{"goal": g, "d_traj": 99, "d_min": 99} for g in unsolved_states if g not in nxt]
    for name, rows in (("ei", ei), ("pos", pos), ("app", app), ("val", val)):
        with gzip.open(out / f"{name}.jsonl.gz", "wt") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    npos = [len(p["positives"]) for p in pos]
    stats = {"runs": st["runs"], "theorems_searched": len(st["theorems"]), "verified_trees": st["verified"],
             "repl_solved": st["solved_repl"], "theorems_with_proof": len(proofs),
             "theorems_with_proof_nonsym": sum(k not in sym for k in proofs),
             "symbolic_solved_in_pool": len(sym & st["theorems"]),
             "ei_pairs": len(ei), "ei_pairs_nonsym": sum(not r["sym"] for r in ei),
             "pos_states": len(pos), "pos_states_ge2": sum(n >= 2 for n in npos),
             "pos_states_match_human": sum(p["n_human"] > 0 for p in pos), "pos_states_found_new": sum(p["found_new"] > 0 for p in pos), "pos_mean": sum(npos) / max(1, len(npos)),
             "app_rows": len(app), "app_pos_frac": sum(r["applies"] for r in app) / max(1, len(app)),
             "val_rows": len(val), "val_dmin_lt_dtraj": sum(r["d_min"] < r["d_traj"] for r in val if r["d_traj"] < 99)}
    (out / "stats.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
