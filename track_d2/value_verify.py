"""Verify the syntax-corrected paired stores and rehearse three CPU rank cursors."""

from collections import Counter
import json
from pathlib import Path

import numpy as np

from . import data_recovery as d, response_balance, value_pack
from .amended import R, load
from .corpus import sha
from .green_verify import reconcile
from .night import active, OUT
from .release import authorize, portable_pack, stamp
from .v4_audit import pair

CURRENT = "1c2507f42ad3182eb32c2c90bc6fb1e08cc8c59c8c033301597838309423f13e"


def require_syntax(nodes, root):
    portable_pack(nodes, root)
    node = nodes[root]
    if node.get("outer_value") != value_pack.BOUNDS or node["proof_gate"] != value_pack.BOUNDS:
        raise ValueError("historical split")


def confirm(folder):
    active()
    trees = pair(folder, OUT / "syntax_b")
    r = load(folder / "receipt.json")
    m = load(folder / "manifest.json")
    g = load(folder / "lineage.json")
    item = load(R / "lineage.json")["datasets"]["syntax_v6"]
    if (
        sha(folder / "manifest.json") != CURRENT
        or r["manifest"] != CURRENT
        or item["manifest"] != CURRENT
        or any(a["training_authorization"] or a["release_approved"] for a in (m, g, r, item))
        or item["assessment"] != "GREEN"
        or m["rights"] != sha(folder / "lineage.json")
        or item["rights"] != m["rights"]
        or r["code"] != sha(Path(value_pack.__file__))
        or r["proof_gate"] != value_pack.BOUNDS
        or sha(folder / "tokenizer.json") != m["tokenizer"]
        or sha(folder / "direct.jsonl") != m["records"]
    ):
        raise ValueError("pins")
    rows, prior, token, sources, families, dropped, events = value_pack.projection()
    with (folder / "direct.jsonl").open() as f:
        if list(map(json.loads, f)) != rows:
            raise ValueError("text")
    direct = g["lineage"][g["direct"]]
    if (
        g["tokenizer"] != token
        or direct["parents"] != sources
        or direct["sha256"] != m["records"]
        or any(g["lineage"][k] != v for k, v in prior.items())
        or direct["families"] != sha(folder / "families.json")
        or families != load(folder / "families.json")
        or direct["excluded"] != sha(folder / "excluded.json")
        or dropped != load(folder / "excluded.json")
        or r["shifts"] != events
        or r["parent_count"] != len(families)
    ):
        raise ValueError("reconstruction")
    for name, h in m["files"].items():
        root = g["packs"][name]
        obj = g["lineage"][root]
        if h != sha(folder / "packed" / name) or obj["sha256"] != h or obj["role"] != name:
            raise ValueError("payload")
        if name.startswith("dense"):
            authorize(g["lineage"], root, "pretraining")
        else:
            require_syntax(g["lineage"], root)
    for old in ["v5b", "extra_pack_a"]:
        a = load(OUT / old / "lineage.json")
        try:
            require_syntax(a["lineage"], a["packs"]["sft.bin"])
        except ValueError:
            pass
        else:
            raise ValueError("obsolete layout")
    if reconcile(folder, folder, m) != r["checks"]:
        raise ValueError("labels")
    return trees, m


def segment(folder, spec, c, steps, state, pin, history, end):
    start = len(history[0])
    dense = np.memmap(folder / "packed/dense.bin", dtype="<u2", mode="r")
    sft = np.memmap(folder / "packed/sft.bin", dtype="<u2", mode="r")
    for rank, h in enumerate(history):
        if d.restore(state, pin, spec, start, rank) != stamp(h):
            raise ValueError("chain")
        for i in range(start, end):
            spans = []
            hashes = []
            count = 0
            if i < len(spec["dense"]):
                for first, size, x, y, total in d.dense(dense, i, rank, c["pad"]):
                    if int((y != -100).sum()) != size:
                        raise ValueError("mask")
                    spans.append([first, size])
                    count += size
                    hashes.append(d.fingerprint(x, y))
            else:
                x, y, total = d.supervised(sft, steps[i - len(spec["dense"])], rank, c)
                count = int((y != -100).sum())
                hashes.append(d.fingerprint(x, y))
            h.append(
                dict(step=i, rank=rank, targets=count, total=total, spans=spans, hashes=hashes)
            )


def main():
    folder = OUT / "syntax_a"
    trees, m = confirm(folder)
    schedule = load(folder / "packed/schedule.json")
    steps = response_balance.per_rank(schedule)
    if Counter(tuple(r) for b in schedule for r in b) != Counter(
        tuple(r) for s in steps for b in s for r in b
    ):
        raise ValueError("coverage")
    n = m["dense_positions"] - 1
    a = [min(d.BLOCK, n - i) for i in range(0, n, d.BLOCK)]
    b = [sum(map(response_balance.labels, s)) for s in steps]
    spec = dict(
        pack=CURRENT,
        rights=m["rights"],
        order=stamp(steps),
        dense=a,
        sft=b,
        world=d.WORLD,
        code=[sha(Path(x)) for x in (__file__, d.__file__, response_balance.__file__)],
    )
    stop = len(a) + len(b)
    cuts = [len(a) - 1, len(a), len(a) + len(b) // 2, stop]
    results = []
    negative = 0
    for sequence in ([stop], cuts):
        hist = [[] for _ in range(d.WORLD)]
        state = d.receipt(spec, 0, hist)
        for end in sequence:
            active()
            segment(
                folder,
                spec,
                m["controls"],
                steps,
                json.loads(json.dumps(state)),
                stamp(state),
                hist,
                end,
            )
            state = d.receipt(spec, end, hist)
            if len(sequence) > 1:
                negative += d.negative(state, spec)
        d.compare(spec, hist)
        results.append(stamp(hist))
    if results[0] != results[1]:
        raise ValueError("restart")
    print(
        json.dumps(
            dict(
                manifest=CURRENT,
                trees=trees,
                code=spec["code"],
                history=results[0],
                cuts=cuts[:-1],
                cursor=state["cursor"],
                negative=negative,
                legacy_rejected=2,
                tail=a[-1],
                min_labels=min(b),
                max_labels=max(b),
                weights=False,
                training_authorization=False,
                release_approved=False,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
