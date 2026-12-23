"""Untimed, source-only roster overlap and inventory coverage. No verifier invocation."""

from pathlib import Path
import json
import sys

from .cpu_budget import reserve
from .native87 import guard, PRIVATE, sha
from .e_opt import OUT
from .shards import require
from .custody_return import immutable
from track_e import fast_joint as f, transport as t
from track_e.digest_offer import pin

PACKET = "72d70abacce95d9b09aefb296cb3f1465a141cffa4820c5e0049f198742209c3"
PLAN = "a1a37547edc8a998425b267a81fa36e2c5706469eee7c776a843d0f3b99e2c2c"
PRODUCER = "68453a3a68d0075c59681c8b173ff4b448fba39c52406b51e0aab551ce2e3e40"


def read(packet, plan):
    root, pins = f.r.link.w.packet(PRIVATE, packet, guard)
    (file,) = [root / k for k, v in pins.items() if v == plan]
    raw = t.read(file.parent, file.name)
    require(pin(raw) == plan)
    data = json.loads(raw)
    require(not data["uses"] and data["training_authorization"] is False)
    return data


def audit():
    guard()
    new = read(PACKET, PLAN)
    require(
        new["schema"] == "track-e/e-fast-practical-shard-provisional-1"
        and new["producer_plan"] == PRODUCER
    )
    local = t.read(PRIVATE / "fast23", "modules.json")
    require(pin(local) == f.LOCAL)
    old = json.loads(local)
    joint = read(f.PACKET, f.PLAN)["modules"]
    require(len(old) == 12 and len(joint) == 8)
    previous = {m["path"] for m in old + joint}
    hashes = {m["source"] for m in old} | {m["source_sha256"] for m in joint}
    scopes = {s["batch"]: s for s in new["scopes"]}
    modules = new["modules"]
    require(
        len(scopes) == 4 and len(modules) == len({m["path"] for m in modules}) == 56
    )
    require(sum(m["attempts"] for m in modules) == 256)
    path_count = sum(m["path"] in previous for m in modules)
    hash_count = sum(m["source_sha256"] in hashes for m in modules)
    coverage = {}
    for tag, project in (("geometry", "DifferentialGeometry"), ("classfield", "Nyll")):
        group = [m for m in modules if m["source"] == tag]
        require(len(group) == 28)
        rev = f.r.prepare87.manifest()["inputs"][project]["revision"]
        for m in group:
            s = scopes[m["batch"]]
            require(
                m["role"] == "provisional_validation"
                and 0 < m["attempts"] == len(m["targets"]) <= 32
            )
            require(
                s["tag"] == tag
                and s["source_revision"] == rev
                and m["path"].startswith(project + "/")
            )
            require(
                all(
                    m[k] == s[k]
                    for k in ("environment", "review", "stage", "offer_manifest")
                )
            )
        b = f.r.audit
        origin, idx, expected, deps, base, _, token = b.plan(PRIVATE, guard, project)
        require(token == f.r.prepare87.manifest()["inputs"][project]["plan"]["token"])
        require(all(idx[m["path"]] == m["source_sha256"] for m in group))
        graph = {}
        for p in expected:
            guard()
            raw = t.read(origin, idx[p], 4 << 20)
            require(pin(raw) == idx[p])
            text = raw.decode()
            edges = b.compiler.b.dependencies(project, text)
            if edges is not None:
                graph[p] = edges | b.compiler.a.additional_imports(text, project)
        prior = t.read(base, "inventory.json")
        require(pin(prior) == b.PREVIOUS[project][1])
        prior = json.loads(prior)
        _, _, legacy, _, _ = b.rec.scope(PRIVATE, guard, project)
        for p in legacy.keys() - prior.keys():
            graph.pop(p, None)
        roots = {m["path"] for m in group}
        reach = b.needed(graph, roots)
        coverage[tag] = dict(
            modules=len(roots),
            claims=sum(m["attempts"] for m in group),
            unavailable=sum(m["attempts"] for m in group if m["path"] not in reach),
            closure=len(reach),
            outside_reference=len(reach.keys() - deps.keys()),
            modules_in_reference=len(roots & deps.keys()),
            claims_in_reference=sum(m["attempts"] for m in group if m["path"] in deps),
        )
    return dict(
        plan=PLAN,
        transport=PACKET,
        producer=PRODUCER,
        local=f.LOCAL,
        joint=f.PLAN,
        path_overlaps=path_count,
        content_overlaps=hash_count,
        coverage=coverage,
        implementation=sha(Path(__file__)),
        admitted=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    with reserve("eo_shardcapacity" + label, 135, 1):
        doc = audit()
        guard()
        immutable(
            OUT / "shard_capacity.json",
            (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode(),
        )
