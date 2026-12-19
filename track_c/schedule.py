"""C02. Optimal empirical order of a fixed, exhaustive tactic portfolio."""
import itertools
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns

from analyze import Index, MENU, SEEDS, heldout, load

NAMES = MENU + ("probe",)


def schedule(rows):
    """Subset zeta transform of costs by exact success mask, then Bellman DP."""
    n = len(rows[0])
    full = (1 << n) - 1
    costs = [[0] * n for _ in range(full + 1)]
    for row in rows:
        mask = sum(1 << i for i, a in enumerate(row) if a[0] == "ok")
        for i, a in enumerate(row):
            costs[mask][i] += a[1]
    for bit in range(n):
        for mask in range(full + 1):
            if mask & (1 << bit):
                prev = costs[mask ^ (1 << bit)]
                costs[mask] = [x + y for x, y in zip(costs[mask], prev)]
    # Remaining set R. Survivors' success mask must be a subset of R.
    values = [0] * (full + 1)
    first = [None] * (full + 1)
    for mask in range(1, full + 1):
        values[mask], first[mask] = min(
            (costs[mask][a] + values[mask ^ (1 << a)], a)
            for a in range(n) if mask & (1 << a))
    order = []
    mask = full
    while mask:
        order.append(first[mask])
        mask ^= 1 << first[mask]
    return order, values[full]


def marginal(rows):
    totals = [sum(a[1] for a in col) for col in zip(*rows)]
    hits = [sum(a[0] == "ok" for a in col) for col in zip(*rows)]
    ids = range(len(hits))
    return {"cheap": sorted(ids, key=totals.__getitem__),
            "freq": sorted(ids, key=hits.__getitem__, reverse=True),
            "ratio": sorted(ids, key=lambda i: hits[i] / max(1, totals[i]), reverse=True)}


def run(row, order):
    hb = ns = 0
    solved = [0] * 4
    for step, i in enumerate(order, 1):
        status, h, t = row[i]
        hb += h
        ns += t
        if status == "ok":
            solved = [int(step <= b) for b in (1, 2, 4, 8)]
            break
    return [hb, ns, step] + solved


def saving(x, y):
    return 100 * (1 - x / y)


def uncertainty(mods):
    rng = random.Random(20261211)
    draws = []
    for _ in range(2000):
        sample = rng.choices(list(mods.values()), k=len(mods))
        a, b = map(sum, zip(*sample))
        draws.append(saving(a, b))
    draws.sort()
    return [round(draws[i], 4) for i in (50, 1949)]


def evaluate(train, test):
    def slate(r):
        return r["r"] + [r["p"]]

    fit = [slate(r) for r in train]
    start = perf_counter_ns()
    g, optimum = schedule(fit)
    fit_ns = perf_counter_ns() - start
    assert optimum == sum(run(row, g)[0] for row in fit)
    global_orders = {"G": g, **marginal(fit), "original": list(range(len(g)))}
    index = Index(set(r["x"]) for r in train)
    rng = {s: random.Random(s) for s in SEEDS}
    agg = defaultdict(lambda: [0] * 7)
    mod = defaultdict(lambda: [0, 0])
    unsolved_hb = 0
    overhead = 0
    for i, r in enumerate(test):
        if i % 100 == 0 and any(Path(p).exists() for p in ("STOP", "PAUSE")):
            raise InterruptedError
        row = slate(r)
        start = perf_counter_ns()
        near = [fit[j] for j in index.nearest(set(r["x"]))]
        local, _ = schedule(near)
        overhead += perf_counter_ns() - start
        winners = [j for j in g if row[j][0] == "ok"]
        if not winners:
            unsolved_hb += sum(a[1] for a in row)
        oracle = [min(winners, key=lambda j: row[j][1])] if winners else g
        orders = dict(global_orders, L=local, local_ratio=marginal(near)["ratio"],
                      oracle=oracle, **{f"random{s}": rng[s].sample(g, len(g)) for s in SEEDS})
        for arm, order in orders.items():
            v = run(row, order)
            assert v[-1] == int(bool(winners))
            agg[arm] = [a + b for a, b in zip(agg[arm], v)]
            if arm in ("L", "G"):
                mod[r["module"]][int(arm == "G")] += v[0]
    return dict(columns=["hb", "ns", "calls", "b1", "b2", "b4", "b8"],
                train=len(train), test=len(test), results=agg,
                global_orders={k: [NAMES[a] for a in o] for k, o in global_orders.items()},
                global_fit_ns=fit_ns, local_inference_ns=overhead, failed_hb=unsolved_hb,
                ci95=uncertainty(mod),
                local_hb_saving_pct=round(saving(agg["L"][0], agg["G"][0]), 4),
                local_time_saving_pct=round(saving(agg["L"][1]+overhead, agg["G"][1]), 4),
                oracle_hb_saving_pct=round(saving(agg["oracle"][0], agg["G"][0]), 4))


def self_test():
    rng = random.Random(20261211)
    for n in range(1, 6):
        for _ in range(10):
            rows = [[(rng.choice(("ok", "error")), rng.randrange(1, 100), 1)
                     for _ in range(n)] for _ in range(6)]
            perm, cost = schedule(rows)
            assert (cost, tuple(perm)) == min(
                (sum(run(row, p)[0] for row in rows), p)
                for p in itertools.permutations(range(n)))


if __name__ == "__main__":
    self_test()
    if len(sys.argv) > 1:
        _, data = load(sys.argv[1])
        print(json.dumps(evaluate([r for r in data if not heldout(r["module"])],
                                  [r for r in data if heldout(r["module"])]),
                         sort_keys=True, indent=2))
