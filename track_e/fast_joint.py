"""Source-only joint cohort coverage. Never use proof outcomes to replace modules."""

from collections import Counter
import json
from . import transport as t, replay88 as r
from .digest_offer import pin, check, encode

PACKET = "04fc33303f5bf4921f72d8e7959dfdb2444a27648f5f84092e6a1cbdcd1a019b"
PLAN = "08ab35f91be955fc8d05066501550d6c1eb407c51b9e0094c43b9b79b53b247d"
PRODUCER = "9116481694018d513caf6ea444de06f9dddb410ec8cf9a6a900c9c76473587df"
LOCAL = "02a37523e9cf635bfe7c7dd37c0d35a153c64c00ba1141ce3ce6cdd53f184659"


def inspect(private, guard):
    base, pins = r.link.w.packet(private, PACKET, guard)
    (file,) = [base / k for k, v in pins.items() if v == PLAN]
    data = t.read(file.parent, file.name)
    check(pin(data) == PLAN)
    j = json.loads(data)
    check(
        j["schema"] == "track-e/e-fast-joint-module-plan-1"
        and j["producer_plan"] == PRODUCER
    )
    check(not j["uses"] and j["training_authorization"] is False)
    local = t.read(private / "fast23", "modules.json")
    check(pin(local) == LOCAL)
    previous = {m["path"]: m["role"] for m in json.loads(local)}
    check(len(previous) == 12)
    scopes = {s["batch"]: s for s in j["scopes"]}
    check(
        len(scopes) == 4
        and len({m["path"] for m in j["modules"]}) == len(j["modules"]) == 8
    )
    result = {}
    seen = set()
    for tag, project in (("geometry", "DifferentialGeometry"), ("classfield", "Nyll")):
        _, built, inventory, origin = r.library(private, guard, project)
        revision = r.prepare87.manifest()["inputs"][project]["revision"]
        for split in ("development", "validation"):
            count = Counter()
            rows = [
                m for m in j["modules"] if m["source"] == tag and m["role"] == split
            ]
            check(len(rows) == 2 and {m["stratum"] for m in rows} == {"short", "long"})
            for m in rows:
                guard()
                p = m["path"]
                check(p.startswith(project + "/") and p not in seen)
                seen.add(p)
                scope = scopes[m["batch"]]
                check(scope["source_revision"] == revision and scope["tag"] == tag)
                check(
                    all(
                        scope[k] == m[k]
                        for k in ("review", "stage", "environment", "offer_manifest")
                    )
                )
                n = m["attempts"]
                check(n == len(m["targets"]) and n > 0)
                count["modules"] += 1
                count["attempts"] += n
                if p in previous:
                    count["overlap_local_" + previous[p]] += 1
                if p not in built:
                    count["missing_build"] += 1
                    continue
                check(built[p]["source"] == m["source_sha256"])
                raw = t.read(origin, m["source_sha256"])
                check(pin(raw) == m["source_sha256"] and m["prefix_bytes"] <= len(raw))
                count["built"] += 1
                count["covered_attempts"] += n
            result[tag + "_" + split] = dict(count)
    check(len(seen) == 8)
    return dict(
        packet=PACKET,
        plan=PLAN,
        producer=PRODUCER,
        local=LOCAL,
        coverage=result,
        admitted=0,
        uses=[],
        training_authorization=False,
    )


def estimate(private, guard, *, visit=None):
    base, pins = r.link.w.packet(private, PACKET, guard)
    (file,) = [base / k for k, v in pins.items() if v == PLAN]
    data = t.read(file.parent, file.name)
    check(pin(data) == PLAN)
    results = {}
    for tag, project in (("geometry", "DifferentialGeometry"), ("classfield", "Nyll")):
        b = r.audit
        origin, idx, expected, deps, _, _, token = b.plan(private, guard, project)
        check(token == r.prepare87.manifest()["inputs"][project]["plan"]["token"])
        scopes = {
            m["path"]: m for m in json.loads(data)["modules"] if m["source"] == tag
        }
        check(
            len(scopes) == 4
            and all(idx[p] == m["source_sha256"] for p, m in scopes.items())
        )
        graph = {}
        for path in expected:
            guard()
            raw = t.read(origin, idx[path], 4 << 20)
            check(pin(raw) == idx[path])
            text = raw.decode()
            edges = b.compiler.b.dependencies(project, text)
            if edges is not None:
                graph[path] = edges | b.compiler.a.additional_imports(text, project)
        reach = b.needed(graph, scopes)
        old, digest = b.PREVIOUS[project]
        inv = t.read(private / ("extension-" + old), "inventory.json")
        check(pin(inv) == digest)
        prior = json.loads(inv)
        missing = reach.keys() - deps.keys()
        matches = sum(
            prior[k]["source"] == idx[k] and prior[k]["files"] == expected[k]
            for k in missing & prior.keys()
        )
        if visit:
            # Never restore a previous hold by traversing a new root.
            _, _, previous, _, _ = b.rec.scope(private, guard, project)
            check(not (reach.keys() & (previous.keys() - prior.keys())))
            check(scopes.keys() <= reach.keys())
            visit(project, origin, idx, expected, reach, token, deps)
        results[tag] = dict(
            source_matches=len(scopes),
            static_closure=len(reach),
            outside_current=len(missing),
            prior_manifest_matches=matches,
            unresolved_roots=len(scopes.keys() - reach.keys()),
        )
    return dict(
        plan=PLAN, estimates=results, uses=[], admitted=0, training_authorization=False
    )
