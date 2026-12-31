"""Open only the pinned candidate-side selections. Never mount the benchmark index."""

from collections import Counter
import json
import os
from .amended import read_graph, PAIRS
from .custody_run import private, Z
from .custody.features import h, encode
from .corpus import sha
from .night import active, OUT

PIN = "1dc87ff1c2396f5bd8191bbfbc3472c255b998e1d3c6ece6e2c9e0e5dae5b8cb"


def verify(path):
    private(path)
    if sha(path / "receipt.json") != PIN:
        raise ValueError("unknown selection")
    r = json.loads((path / "receipt.json").read_bytes())
    for name, pin in r["files"].items():
        if sha(private(path / name)) != pin:
            raise ValueError("selection drift")
    return r


def immutable(p, data):
    if p.exists():
        if private(p).read_bytes() != data:
            raise ValueError("conflicting return")
    else:
        with p.open("xb") as f:
            f.write(data)


def materialize():
    active()
    os.umask(0o077)
    src = Z / "work/eleven_a"
    receipt = verify(src)
    verify(Z / "work/eleven_b")
    d = OUT / "screening2"
    d.mkdir(exist_ok=True)
    private(d)
    raw = json.loads((src / "base.json").read_bytes())
    rows = [[u, role] for u, _, _, role in raw["rows"]]
    if (
        len(set(u for u, _ in rows)) != len(rows)
        or Counter(k for _, k in rows) != receipt["counts"]["base"]
    ):
        raise ValueError("census")
    # Only opaque *candidate* handles and roles cross to the pack builder.
    immutable(d / "allow.json", encode(rows))
    history = dict(json.loads((src / "history").read_bytes()))
    checks = {}
    for v in [2, 3]:
        read_graph(v)
        source, pack, _ = PAIRS[v]
        fit = set(json.loads((pack / "fit.json").read_bytes()))
        counts = Counter()
        with (source / "direct.jsonl").open("rb") as f:
            for k, u, _, _ in map(json.loads, f):
                if k not in ("source", "whole"):
                    continue
                tag = history.get(h(["v6", u]))
                if tag:
                    counts[k + "_" + tag] += 1
                    if u in fit:
                        counts["fit_" + tag] += 1
        checks[str(v)] = counts
    immutable(src.parent.parent / "audit/impact.json", encode(checks))
    e = private(Z.parent / "lvr-e-private") / "screening2"
    e.mkdir(exist_ok=True)
    private(e)
    for name in (
        "init.json",
        "range.json",
        "additional0.json",
        "additional1.json",
        "additional2.json",
        "additional3.json",
        "additional4.json",
        "additional5.json",
        "additional6.json",
        "additional7.json",
        "additional8.json",
    ):
        immutable(e / name, (src / name).read_bytes())
    print(json.dumps(dict(allow=sha(d / "allow.json"), impact=checks)))


if __name__ == "__main__":
    materialize()
