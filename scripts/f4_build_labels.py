#!/usr/bin/env python3
"""F4 (V64) labels from the label-search tree dumps (followons/F4_v64_value_pilot_spec.md §3, §4).

Per searched theorem (tree + result record; KV/seeded search, cold verification):
  solved AND verified -> positives: the states on the proof path (root .. closer's parent), target gamma**d, d = tactic
                         steps still needed on that path (d >= 1); off-path states are excluded
  not solved          -> negatives: up to 40 states (uniform, seeded per theorem), target 0
  solved, not verified -> theorem excluded (ambiguous)
Splits: train targets by file (split.json: train / val / cal); OOD cells (c4, c5) -> "ood" or "oodbeta" (beta set).
Writes private gz files /home/c/spongn/lvr_share/f4/labels_<split>.jsonl.gz ({"goal", "v", "pos", "key"}) unless
--dry. Prints aggregates and the pre-flight projection (spec §4): projected cal positives at the full target count.
  f4_build_labels.py [--dry] [--gamma 0.9]"""
import collections
import glob
import gzip
import json
import random
import sys
import zlib
from pathlib import Path

L = Path(__import__("os").environ.get("F4_LABELS", "/tmp/lvr-spongn/learnpilots/f4/labels"))
T = Path("/home/c/spongn/lvr_share/f4")
GAMMA = float(sys.argv[sys.argv.index("--gamma") + 1]) if "--gamma" in sys.argv else 0.9
NEG_PER_TREE = 40


def main(dry):
    split = json.loads((T / "split.json").read_text())
    beta = {(d["file"], d["decl_line"]) for d in map(json.loads, open(T / "ood_beta.jsonl"))}
    launched = [T / f"train_{c.name}.jsonl" for c in L.glob("c*") if (T / f"train_{c.name}.jsonl").exists()]
    targets = {"train": sum(1 for f in launched for _ in open(f))}       # only cells that were launched
    cal_targets = sum(1 for f in launched for d in map(json.loads, open(f)) if split[d["file"]] == "cal")
    out = collections.defaultdict(list); st = collections.Counter()
    for cell in sorted(L.glob("c*")):
        res = {}
        for f in cell.glob("results_*.jsonl"):
            for d in map(json.loads, open(f)):
                res[(d["file"], d["decl_line"])] = d
        for f in cell.glob("trees_*.jsonl.gz"):
            lines = []
            try:                                                  # live shard: keep the complete lines read so far
                with gzip.open(f, "rt") as g:
                    for line in g:
                        lines.append(line)
            except (EOFError, OSError, zlib.error):
                pass
            for line in lines:
                try:
                    t = json.loads(line)
                except json.JSONDecodeError:
                    continue
                key = (t["file"], t["decl_line"]); r = res.get(key)
                if r is None or not t.get("nodes"):
                    continue
                ood = cell.name in ("c4", "c5")
                sp = ("oodbeta" if key in beta else "ood") if ood else split[t["file"]]
                st[f"searched_{sp}"] += 1
                nodes = {n["id"]: n for n in t["nodes"]}
                if r.get("solved"):
                    if not r.get("verified"):
                        st[f"solved_unverified_{sp}"] += 1; continue
                    st[f"solved_{sp}"] += 1
                    path, nid = [], t["closer"]["parent"]
                    while nid is not None:
                        path.append(nid); nid = nodes[nid]["parent"]
                    L_ = nodes[path[0]]["depth"] + 1                 # proof length on this path
                    for nid in path:
                        d = L_ - nodes[nid]["depth"]
                        out[sp].append({"goal": nodes[nid]["goal"], "v": GAMMA ** d, "pos": 1, "key": list(key)})
                        st[f"pos_{sp}"] += 1
                else:
                    ids = sorted(nodes)
                    rng = random.Random(zlib.crc32(f"{key[0]}|{key[1]}".encode()))
                    for nid in (ids if len(ids) <= NEG_PER_TREE else rng.sample(ids, NEG_PER_TREE)):
                        out[sp].append({"goal": nodes[nid]["goal"], "v": 0.0, "pos": 0, "key": list(key)})
                        st[f"neg_{sp}"] += 1
    searched_train = sum(st[f"searched_{s}"] for s in ("train", "val", "cal"))
    proj = None
    if st["searched_cal"]:
        proj = round(st["pos_cal"] / st["searched_cal"] * cal_targets * 0.89)   # x0.89: unsearchable share (dev panel)
    agg = {"stats": dict(st), "train_targets": targets["train"], "cal_targets": cal_targets,
           "searched_train_total": searched_train, "projected_cal_positives": proj, "gamma": GAMMA}
    print(json.dumps(agg, indent=1))
    if not dry:
        for sp, rows in out.items():
            p = T / f"labels_{sp}.jsonl.gz"
            with gzip.open(p, "wt") as f:
                for r in rows:
                    f.write(json.dumps(r) + "\n")
            p.chmod(0o600)
        (T / "labels_stats.json").write_text(json.dumps(agg, indent=1)); (T / "labels_stats.json").chmod(0o600)


if __name__ == "__main__":
    main("--dry" in sys.argv)
