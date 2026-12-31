"""Exact positive lineage for the separately rebuilt v4 source and vocabulary."""

import json
from pathlib import Path
from collections import defaultdict

from .corpus import sha
from .night import OUT, active
from .release import authorize, stamp
from .release_audit import LICENSE
from .release_v4 import AUDIT, CANONICAL, load

SOURCES = OUT / "v4a"
PACK = OUT / "green4a"
SOURCE_PIN = "7e53884a5e8eb27ee6a79970b1c7f489f965fce2d1941791ee8cc01643dfa1da"
PACK_PIN = "f5416467dbe8b04323c4929f709f9ca6b6b7cd4c3b4153481601e18ae9908f4c"


def binding():
    return dict(
        lineage=sha(SOURCES / "lineage.json"),
        inputs=sha(SOURCES / "direct.jsonl"),
        implementation=sha(Path(__file__)),
        source=load(SOURCES, "lineage.json")["direct"],
    )


def reviewed(root, use):
    active()
    if sha(root / "lineage.json") != SOURCE_PIN:
        raise ValueError("unapproved history graph")
    g = load(root, "lineage.json")
    nodes = g["lineage"]
    key = g["direct"]
    d = nodes[key]
    if g["version"] != 4 or g["release_approved"] or set(nodes) != authorize(nodes, key, use):
        raise ValueError("lineage")
    for field, filename in [
        ("register", "direct-parents.json"),
        ("notices", "direct-notices.json"),
        ("grants", "grants.json"),
        ("sha256", "direct.jsonl"),
        ("excluded", "excluded.json"),
    ]:
        if d[field] != sha(root / filename):
            raise ValueError(field)
    grants = load(root, "grants.json")
    subsets = defaultdict(dict)
    credits = defaultdict(dict)
    for u, v in load(root, "direct-parents.json").items():
        subsets[v["revision"]][u] = v
    for p, c in load(root, "direct-notices.json").items():
        credits[c["revision"]][p] = c
    if (
        not subsets.keys() == credits.keys() == grants.keys() == g["sources"].keys()
        or d["project"] != CANONICAL
    ):
        raise ValueError("revisions")
    for rev, node in g["sources"].items():
        s = nodes[node]
        if (
            s["revision"] != rev
            or s["notice"] != LICENSE
            or s["audit"] != AUDIT
            or s["attribution"] != stamp(credits[rev])
            or s["sha256"] != stamp(subsets[rev])
            or grants[rev]["revision"] != rev
            or grants[rev]["sha256"] != LICENSE
            or {m["path"] for m in subsets[rev].values()} != credits[rev].keys()
        ):
            raise ValueError("source")
    return g


def verify_pack(base, green):
    active()
    src = reviewed(base, "supervision")
    if sha(green / "manifest.json") != PACK_PIN:
        raise ValueError("unapproved pack")
    meta = load(green, "manifest.json")
    if sha(green / "lineage.json") != meta["rights"] or meta["release_approved"]:
        raise ValueError("rights")
    g = load(green, "lineage.json")
    graph = g["lineage"]
    if (
        g["direct"] != src["direct"]
        or g["release_approved"]
        or sha(green / "fit.json") != meta["fit_ids"]
        or graph[g["fit"]]["parent_ids"] != meta["fit_ids"]
        or meta["vocab"] != 8192
        or meta["records"] != sha(base / "direct.jsonl")
    ):
        raise ValueError("drift")
    if (
        graph[g["tokenizer"]]["sha256"] != meta["tokenizer"]
        or graph[g["tokenizer"]]["controls"] != meta["controls"]
        or any(sha(green / name) != meta["tokenizer"] for name in ["tokenizer.json", "repeat.json"])
    ):
        raise ValueError("vocabulary")
    authorize(graph, g["tokenizer"], "tokenizer")
    with (base / "direct.jsonl").open() as f:
        fit = [
            u
            for k, u, x, y in map(json.loads, f)
            if k in {"definition", "source"} and int(u, 16) % 37
        ]
    if load(green, "fit.json") != fit:
        raise ValueError("fit membership")
    for name, h in meta["files"].items():
        k = g["packs"][name]
        authorize(graph, k, "pretraining" if name.startswith("dense") else "supervision")
        if sha(green / "packed" / name) != h or graph[k]["sha256"] != h:
            raise ValueError("payload")
    return g, meta
