"""Review-load measurement on fixed training splits only, without a clearance path."""

from collections import Counter, defaultdict
import json
from pathlib import Path

from . import screen_training
from .amended import load
from .corpus import sha
from .night import OUT, active
from .release import stamp

# Only applications, binders, lets and projections have expression children.
CHILDREN = {
    "app": (1, 2),
    "forall": (2, 3),
    "lam": (2, 3),
    "let": (1, 2, 3),
    "proj": (3,),
    "sort": (),
    "b": (),
    "const": (),
    "n": (),
    "str": (),
}


def trees(expr):
    seen = set()

    def visit(t):
        children = CHILDREN[t[0]]
        n = 1 + sum(visit(t[i]) for i in children)
        if 3 <= n <= 32:
            seen.add(stamp(t))
        return n

    visit(expr[1])
    return seen


def windows(text):
    return {tuple(text[i : i + 5]) for i in range(max(1, len(text) - 4))}


def routes(h, a, b, threshold):
    if not h:
        return ()
    flags = []
    if 100 * h >= threshold * (a + b - h):
        flags.append("jaccard")
    if 100 * h >= 90 * min(a, b):
        flags.append("containment")
    return flags


class Index:
    def __init__(self, rows, threshold):
        self.threshold = threshold
        self.rows = rows
        self.postings = defaultdict(list)
        for i, group in enumerate(rows):
            for key in group:
                self.postings[key].append(i)

    def lookup(self, q, verify=False):
        hits = Counter(i for x in q for i in self.postings.get(x, ()))
        found = {
            i: set(flags)
            for i, h in hits.items()
            if (flags := routes(h, len(q), len(self.rows[i]), self.threshold))
        }
        if verify:
            direct = {}
            for i, other in enumerate(self.rows):
                h = len(q & other)
                if not h:
                    continue
                flags = set()
                if h * 100 >= len(q | other) * self.threshold:
                    flags.add("jaccard")
                if h * 10 >= min(len(other), len(q)) * 9:
                    flags.add("containment")
                if flags:
                    direct[i] = flags
            if found != direct:
                raise ValueError("retrieval")
        return found


def split(groups):
    order = sorted(groups, key=lambda h: (len(groups[h]) == 1, stamp(["calibration", h])))
    index = [sorted(groups[h])[0] for h in order[:5000]]
    repeats = [(u, i) for i, h in enumerate(order[:5000]) for u in sorted(groups[h])[1:]]
    probes = [sorted(groups[h])[0] for h in order[5000:10000]]
    if len(index) != 5000 or len(probes) != 5000 or len(set(index + probes)) != 10000:
        raise ValueError("split")
    return index, repeats, probes


def data():
    pin, jobs, types = screen_training.roster()
    p = OUT / "value_all"
    r = load(p / "receipt.json")
    if (
        any(r[k] != v for k, v in pin.items())
        or sha(p / "rows.jsonl") != r["result"]
        or r["count"] != len(types)
    ):
        raise ValueError("unbound")
    order = [row["id"] for _, _, rows in jobs for row in sorted(rows, key=lambda r: r["line"])]
    groups = defaultdict(list)
    shifts = {}
    with (p / "rows.jsonl").open() as f:
        for u, row in zip(order, map(json.loads, f), strict=True):
            k, t, expr, d = row
            if u != k or types[u] != stamp(expr) or bool(t) != (d is not None):
                raise ValueError("evidence")
            shifts[u] = d
            if t:
                groups[types[u]].append(u)
    if sum(d is None for d in shifts.values()) != r["incomplete"]:
        raise ValueError("missing")
    return p, r, groups, shifts


def main():
    p, r, groups, _ = data()
    ref, repeats, probes = split(groups)
    selected = set(ref + probes + [u for u, _ in repeats])
    docs = {}
    with (p / "rows.jsonl").open() as f:
        for j, line in enumerate(f):
            if j % 2000 == 0:
                active()
            u, t, expr, _ = json.loads(line)
            if u in selected:
                docs[u] = stamp(t), stamp(expr), windows(t), trees(expr)
    if selected != docs.keys():
        raise ValueError("coverage")
    left = Index([docs[u][2] for u in ref], 70)
    right = Index([docs[u][3] for u in ref], 75)
    exact = defaultdict(set)
    for i, u in enumerate(ref):
        exact[docs[u][0]].add(i)
    controls = Counter()
    for u, i in repeats:
        t, h, a, b = docs[u]
        if h != docs[ref[i]][1]:
            raise ValueError("control")
        controls["structural"] += 1
        controls["literal"] += int(i in exact[t])
        controls["near_surface"] += int(i in left.lookup(a, True))
        controls["near_tree"] += int(i in right.lookup(b, True))
    counts = Counter()
    pairs = Counter()
    breadth = []
    samples = set(sorted(probes, key=lambda u: stamp(["exhaustive", u]))[:100])
    for j, u in enumerate(probes):
        if j % 250 == 0:
            active()
        t, _, a, b = docs[u]
        f = left.lookup(a, u in samples)
        g = right.lookup(b, u in samples)
        hits = set(f) | set(g) | exact.get(t, set())
        counts["literal"] += int(t in exact)
        counts["no_typed_windows"] += int(not b)
        counts["any"] += int(bool(hits))
        breadth.append(len(hits))
        for kind, flags in (("surface", f), ("tree", g)):
            counts[kind] += int(bool(flags))
            for measure in ("jaccard", "containment"):
                n = sum(measure in v for v in flags.values())
                counts[kind + "_" + measure] += int(n > 0)
                pairs[kind + "_" + measure] += n
        jac = {i for m in (f, g) for i, x in m.items() if "jaccard" in x}
        counts["any_jaccard"] += bool(jac)
        pairs["any_jaccard"] += len(jac)
        pairs["any"] += len(hits)
    report = dict(
        source=sha(p / "receipt.json"),
        code=sha(Path(__file__)),
        rows=r["count"],
        incomplete=r["incomplete"],
        split=stamp([ref, repeats, probes]),
        reference=len(ref),
        probes=len(probes),
        repeat_controls=controls,
        queries=counts,
        pairs=pairs,
        max_hits=max(breadth),
        exhaustive_queries=len(samples) + len(repeats),
        protected_inputs=0,
        uses=[],
        authorization=False,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
