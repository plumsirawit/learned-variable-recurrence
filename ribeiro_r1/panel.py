"""R1 proposed Clarification 1. Bind the outcome-free Pilot 1 roster and fallback set."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import cell, compare, key, read

ROSTER = "2b2e12a96418cd8d4243bbc636aa7f2ecefa365587503565fd113123426ef876"
FALLBACKS = "b43baf72dbb79fdbaebec61db07000d8414de973f989ea3d806883a2b853e591"


def reference(path, digest, n, files):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("wrong Science commitment")
    rows = json.loads(raw)
    keys = {tuple(r) for r in rows}
    if len(rows) != n or len(keys) != n or len({f for f, _ in keys}) != files:
        raise ValueError("wrong reference coverage")
    return keys


def bind(candidates, roster, fallbacks):
    wanted = reference(roster, ROSTER, 710, 231)
    fallback = reference(fallbacks, FALLBACKS, 23, 20)
    rows = [key(r) for r in read(candidates)]
    if (len(rows), len({k[:2] for k in rows}), len({k[0] for k in rows})) != (800, 800, 245):
        raise ValueError("wrong candidate list")
    panel = {k for k in rows if k[:2] in wanted}
    if len(panel) != 710 or not fallback <= wanted:
        raise ValueError("reference outside candidates")
    return panel, fallback


def main():
    ap = argparse.ArgumentParser()
    for label in ("candidates", "roster", "fallbacks", "search"):
        ap.add_argument(label, type=Path)
    a = ap.parse_args()
    panel, fallback = bind(a.candidates, a.roster, a.fallbacks)
    direct = {k for k in panel if k[:2] not in fallback}
    scores, totals = {}, {}
    for arm in ("tied", "untied"):
        for seed in (1, 2):
            name = f"r1_{arm}_s{seed}"
            root = a.search / name
            shards = [root / f"results_{i}.jsonl" for i in range(5)]
            if set(root.glob("results_*.jsonl")) != set(shards):
                raise ValueError("unexpected shard layout")
            rows = (r for f in shards for r in read(f))
            scores[arm, seed], totals[name] = cell(rows, panel, fallback)
    sensitivity = compare(direct, scores)
    del sensitivity["recommend_replication"]
    print(json.dumps(dict(cells=totals, contrast=compare(panel, scores),
                          prefix_only_descriptive=sensitivity), allow_nan=False))


if __name__ == "__main__":
    main()
