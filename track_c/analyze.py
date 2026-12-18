"""Exact fixed-menu replay. Standard library only, Python >=3.10."""
import hashlib
import heapq
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

SEEDS = (17, 29, 43)
BUDGETS = (1, 2, 3, 7)
MENU = ("rfl", "assumption", "contradiction", "omega", "grind only",
        "simp_all only", "solve_by_elim only")


def heldout(module):
    return int(hashlib.sha256(module.encode()).hexdigest(), 16) % 5 == 0


def load(path):
    data, done = [], None
    with open(path) as f:
        for line in f:
            if line.startswith("DONE "):
                done = int(line.split()[1])
            elif line.startswith("ROW "):
                r = json.loads(line[4:])
                assert len(r["r"]) == len(MENU)
                assert (r["k"] is not None) == (r["p"][0] == "partial") == (r["f"] is not None)
                assert r["k"] is None or len(r["k"]) == len(MENU)
                data.append(r)
    if not data or done != len(data) or len({r["name"] for r in data}) != done:
        raise ValueError("Incomplete or duplicated collection")
    unique = {}
    for r in sorted(data, key=lambda a: (a["module"], a["name"])):
        unique.setdefault(r["type"], r)
    return data, list(unique.values())


def closed(r):
    return r["p"][0] == "ok"


def effect(r):
    return {"probe:" + r["p"][0]} | {"f:" + a for a in r["f"] or []}


def actions(r, state):
    if state in ("R", "N"):
        return r["r"]
    k = r["k"] or r["r"]
    return k if state == "K" else k + r["r"]


class Index:
    """Sparse exact Jaccard with stable train-order ties."""
    def __init__(self, keys):
        self.postings = defaultdict(list)
        self.sizes = []
        for i, xs in enumerate(keys):
            self.sizes.append(len(xs))
            for x in xs:
                self.postings[x].append(i)
        self.ns = 0
        self.calls = 0

    def nearest(self, q):
        start = time.perf_counter_ns()
        counts = [0] * len(self.sizes)
        for x in q:
            for i in self.postings.get(x, ()):
                counts[i] += 1
        scores = [c / (n + len(q) - c) for c, n in zip(counts, self.sizes)]
        ids = heapq.nlargest(32, range(len(scores)), key=scores.__getitem__)
        self.ns += time.perf_counter_ns() - start
        self.calls += 1
        return ids


def order(labels, coverage=False):
    # Bit i corresponds to training neighbour i.
    remaining = -1
    pending = list(range(len(labels)))
    result = []
    while pending:
        best = max(pending, key=lambda a: (labels[a] & remaining).bit_count())
        pending.remove(best)
        result.append(best)
        if coverage:
            remaining &= ~labels[best]
    return result


def masks(rows, state):
    result = [0] * (len(MENU) * (2 if state == "J" else 1))
    for i, r in enumerate(rows):
        for a, (status, _, _) in enumerate(actions(r, state)):
            if status == "ok":
                result[a] |= 1 << i
    return result


def replay(r, state, ranking, budget):
    calls = 0
    ns = hb = 0
    trials = actions(r, state)
    path = [] if state == "N" else [r["p"]]
    path.extend(trials[i] for i in ranking[:budget + (state == "N")])
    for status, h, t in path:
        calls += 1
        hb += h
        ns += t
        if status == "ok":
            return 1, calls, hb, ns
    return 0, calls, hb, ns


def interval(modules, deltas, seed=20261211):
    sums = defaultdict(float)
    counts = Counter(modules)
    for m, d in zip(modules, deltas, strict=True):
        sums[m] += d
    rng = random.Random(seed)
    groups = list(counts)
    vals = []
    for _ in range(2000):
        draw = rng.choices(groups, k=len(groups))
        vals.append(100 * sum(sums[g] for g in draw) / sum(counts[g] for g in draw))
    vals.sort()
    return [round(x, 4) for x in (100 * sum(deltas) / len(deltas), vals[50], vals[1949])]


def evaluate(train, test):
    pool = [r for r in train if not closed(r)]
    indices = {
        "X": Index(set(r["x"]) for r in pool),
        "F": Index(set(r["x"]) | effect(r) for r in pool),
        "N": Index(set(r["x"]) for r in train),
    }
    rngs = {s: random.Random(s) for s in SEEDS}
    random_orders = {s: random.Random(s) for s in SEEDS}
    global_k = order(masks(pool, "K"))
    results = defaultdict(list)
    for i, r in enumerate(test):
        if i % 100 == 0 and any(Path(p).exists() for p in ("STOP", "PAUSE")):
            raise InterruptedError
        x = set(r["x"])
        # Avoid both querying and charging the index on early closure.
        def local(which, key, source=pool):
            if which != "N" and closed(r):
                return []
            return [source[j] for j in indices[which].nearest(key)]

        nx = local("X", x)
        nf = local("F", x | effect(r))
        nn = local("N", x, train)
        orders = {"K-global": global_k}
        for state in ("K", "R", "J"):
            for policy, neighbours in (("X", nx), ("F", nf)):
                labels = masks(neighbours, state)
                orders[state + "-" + policy] = order(labels)
                orders[state + "-" + policy + "cov"] = order(labels, True)
        for s in SEEDS:
            u = local("F", x | effect(rngs[s].choice(pool)))
            orders[f"K-U{s}"] = order(masks(u, "K"))
            orders[f"K-rand{s}"] = random_orders[s].sample(range(len(MENU)), len(MENU))
        orders["N-X"] = order(masks(nn, "N"))
        orders["N-Xcov"] = order(masks(nn, "N"), True)
        for arm, rank in orders.items():
            for b in BUDGETS:
                results[f"{arm}/{b}"].append(replay(r, arm[0], rank, b))

    summary = {}
    for arm, records in results.items():
        n, c, h, t = map(sum, zip(*records))
        summary[arm] = [n, c, h, round(t / 1e6, 3)]
    mods = [r["module"] for r in test]
    scores = {arm: [v[0] for v in seq] for arm, seq in results.items()}
    scores["K-U/1"] = [sum(row) / len(SEEDS)
                       for row in zip(*(scores[f"K-U{s}/1"] for s in SEEDS))]
    deltas = {}
    for a, b in [("K-F/1", "K-X/1"), ("K-F/1", "K-U/1"), ("K-X/1", "R-X/1"),
                 ("K-X/7", "R-X/7"), ("K-F/1", "K-X/2"), ("K-F/1", "N-Xcov/1"),
                 ("K-X/1", "K-global/1"), ("R-F/1", "R-X/1")]:
        delta = [x - y for x, y in zip(scores[a], scores[b])]
        deltas[a + " minus " + b] = interval(mods, delta)
    switches = {}
    for a, name in enumerate(MENU):
        discord = Counter((row["k"][a][0] == "ok", row["r"][a][0] == "ok")
                          for row in test if row["k"])
        switches[name] = [discord[True, False], discord[False, True], discord[True, True]]
    return dict(arms=summary, delta_pp=deltas, switches=switches,
                index_calls_ms={k: [v.calls, round(v.ns / 1e6, 3)] for k, v in indices.items()})


def main(path):
    data, rows = load(path)
    train = [r for r in rows if not heldout(r["module"])]
    test = [r for r in rows if heldout(r["module"])]
    assert train and test
    attempts = [a for r in data for a in [r["p"]] + r["r"] + (r["k"] or [])]
    info = dict(raw_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                raw=len(data), train=len(train), test=len(test),
                test_modules=len({r["module"] for r in test}),
                test_probe=Counter(r["p"][0] for r in test),
                attempts=Counter(a[0] for a in attempts),
                attempt_seconds=round(sum(a[2] for a in attempts) / 1e9, 3),
                columns=["solved", "calls", "raw_hb", "tactic_ms"],
                switches_columns=["K only", "R only", "both"])
    print(json.dumps(info | evaluate(train, test), sort_keys=True, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
