"""R1 paired, file-clustered analysis. Read private inputs, emit only aggregates."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import random


def read(path):
    with path.open() as f:
        yield from map(json.loads, f)


def key(r):
    k = (r["file"], r["decl_line"], r["decl"])
    if type(k[1]) is not int or k[1] < 1 or any(type(v) is not str or not v for v in (k[0], k[2])):
        raise ValueError("bad theorem key")
    return k


def cell(rows, panel, fallback=frozenset()):
    scores = {}
    calls = clocks = solved = 0
    for r in rows:
        k = key(r)
        if k in scores or k not in panel or r.get("prefix") is not (k[:2] not in fallback):
            raise ValueError("duplicate, off-panel or unexpected start state")
        if type(r["solved"]) is not bool or (r["solved"] and type(r.get("verified")) is not bool):
            raise ValueError("invalid verification status")
        if not r["solved"] and r.get("verified") is not None and r.get("verified") is not False:
            raise ValueError("verification without a proof")
        scores[k] = int(r.get("verified") is True)
        solved += r["solved"]
        st = r["stats"]
        calls += st["run"] + st["replay_calls"]
        clocks += int(not r["solved"] and r["s"] >= 600 and not st.get("call_cap"))
    if scores.keys() != panel:
        raise ValueError("incomplete panel")
    return scores, dict(solved=solved, verified=sum(scores.values()), calls=calls, clock_proxy=clocks)


def exact(g, l):
    n = g+l
    return min(1.0, 2*sum(math.comb(n, i) for i in range(min(g, l)+1)) / (1 << n))


def compare(panel, cells):
    sums = defaultdict(int)
    sizes = defaultdict(int)
    seeds = []
    for seed in (1, 2):
        t, u = cells["tied", seed], cells["untied", seed]
        diffs = {k: t[k]-u[k] for k in panel}
        seeds.append(dict(seed=seed, gain=sum(d == 1 for d in diffs.values()),
                          loss=sum(d == -1 for d in diffs.values()), pp=100*sum(diffs.values())/len(panel)))
        for k, d in diffs.items():
            sums[k[0]] += d
            sizes[k[0]] += 1
    files = sorted(sizes)
    total, n = sum(sums.values()), sum(sizes.values())
    rng = random.Random(20261229)
    draws = []
    for _ in range(10000):
        sample = [rng.choice(files) for _ in files]
        draws.append(100*sum(sums[f] for f in sample)/sum(sizes[f] for f in sample))
    draws.sort()
    lo, hi = draws[249], draws[9749]
    loo = [100*(total-sums[f])/(n-sizes[f]) for f in files]
    gain, loss = (sum(s[k] for s in seeds) for k in ("gain", "loss"))
    return dict(pairs=n, files=len(files), by_seed=seeds, pp=100*total/n,
                ci95_pp=[lo, hi], leave_one_file_out_pp=[min(loo), max(loo)],
                pooled_gain=gain, pooled_loss=loss, pooled_exact_p=exact(gain, loss),
                recommend_replication=lo > 0 and all(s["pp"] > 0 for s in seeds))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("panel", type=Path)
    ap.add_argument("search", type=Path)
    a = ap.parse_args()
    roster = [key(r) for r in read(a.panel)]
    panel = set(roster)
    if (len(roster), len(panel), len({k[:2] for k in panel}), len({k[0] for k in panel})) != (710,710,710,245):
        raise ValueError("wrong roster")
    scores, totals = {}, {}
    for arm in ("tied", "untied"):
        for seed in (1, 2):
            name = f"r1_{arm}_s{seed}"
            root = a.search / name
            files = [root / f"results_{i}.jsonl" for i in range(5)]
            if set(root.glob("results_*.jsonl")) != set(files):
                raise ValueError("unexpected shard layout")
            scores[arm, seed], totals[name] = cell((r for f in files for r in read(f)), panel)
    print(json.dumps(dict(cells=totals, contrast=compare(panel, scores)), allow_nan=False))


if __name__ == "__main__":
    main()
