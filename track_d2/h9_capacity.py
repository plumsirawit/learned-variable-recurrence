"""Bound H9 expansion needs from pinned inventories. No compiler or grant."""

from collections import Counter
import json

from .cpu_budget import reserve
from .native87 import PRIVATE, guard, spec
from .shards import require


def measure():
    from track_e import h9_link as link, replay88 as replay
    from track_e.digest_offer import pin, encode
    from track_e.transport import read

    guard()
    root = link.hg.REPORT
    review = (root / "rights88.json").read_bytes()
    require(pin(review) == replay.RIGHTS)
    doc = json.loads(review)
    folder = "geometry-rights88-" + pin(encode([doc["review"], doc["reviewer"]]))
    raw = read(PRIVATE / folder, "index.json")
    require(pin(raw) == doc["index"])
    rows = json.loads(raw)
    require(sum(x["local"] for x in rows.values()) == 1084)
    project = spec("g")["project"]
    b = link.b
    token, expected = b.PREVIOUS[project]
    raw = read(PRIVATE / ("extension-" + token), "inventory.json")
    require(pin(raw) == expected)
    prior = json.loads(raw)
    graph = {}
    origin = PRIVATE / ("recovery87-" + doc["revision"])
    for path, rec in rows.items():
        guard()
        if rec["status"] == "hold" or rec["uses"]:
            continue
        data = read(origin, rec["source"], 4 << 20)
        require(pin(data) == rec["source"])
        deps = b.compiler.b.dependencies(project, data.decode())
        if deps is not None:
            graph[path] = deps | b.compiler.a.additional_imports(data.decode(), project)
    raw = (root / "screening_reuse1.json").read_bytes()
    require(pin(raw) == link.hg.REGISTER)
    offers = json.loads(raw)["offers"]
    counts = Counter()
    for label, _, _, _, packet, _, _ in link.SCOPES:
        raw = read(PRIVATE / "screening-reuse1", label + ".json")
        require(pin(raw) == offers[label]["subset"])
        selected = {v[0]: v[1] for v in json.loads(raw)["rows"]}
        src, pins = link.w.packet(PRIVATE, packet, guard)
        name = f"e-evidence-20261222-{label}-01"
        (c,) = link.ej.archive(
            src / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1
        )
        for q in c["strict"]:
            u = q["evidence"]["handle"]
            if u in selected:
                require(selected.pop(u) == link.ej.digest(q["evidence"]))
                counts[q["row"]["local_receipt"]["path"]] += 1
        require(not selected)
    require(sum(counts.values()) == 3493 and counts.keys() <= rows.keys())
    needed = b.needed(graph, counts)
    new = {k for k in needed if not rows[k]["local"]}
    reusable = {
        k for k in new & prior.keys() if prior[k]["source"] == rows[k]["source"]
    }
    guard()
    return dict(
        roots=len(counts),
        closure=len(needed),
        outside_current=len(new),
        prior_source_matches=len(reusable),
        unresolved=sum(n for k, n in counts.items() if k not in needed),
        pre_lexical=True,
        admitted=0,
    )


if __name__ == "__main__":
    with reserve("eo_h9capacity", 135, 1):
        print(json.dumps(measure(), sort_keys=True))
