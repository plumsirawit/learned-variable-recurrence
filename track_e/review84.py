"""Reconcile screening31 replay lanes with exact original source and role pairs."""

from collections import Counter
from . import replay84 as run, paired84 as paired81, review81, math_research as old
from . import axel_review, axel_replay, transport as t, original_offer, released_export
from .digest_offer import check, pin, encode

LANES = {"MathResearch": {
    "a": "905c107f9e1c0db71186a4bbab117b9ee39ad18e17860d973a07e36235bee163",
    "b": "85485ce9c201dba46e33f3810e85138dc397c4369ee6a76195083c27d144c0a9",
    "owner": "911bf8af4279cbaa8f47b0810899b0a0a4c52dbf637778467e8a1d674bf688d6",
}}


def audit(private, guard, project):
    check(project == "MathResearch")
    _, built, sources, deps = run.library(private, guard)
    label = paired81.RESEARCH[0]
    rows, pair = paired81.selected(private, guard)
    check(pin(encode(pair)) == run.GRANT and len(rows) == 349)
    lanes = LANES[project]
    ids, reports = readback(private, guard, project, run.BUILD, lanes, "pairs84-",
                                      sources, deps, run.GRANT, 328, 228)
    expected = {q["example_id"]: x["path"] for q, x, *_, state in rows
                if state == "lexical_pass" and x["path"] in built}
    check(ids == expected and len(ids) == 328)
    excluded = {q["example_id"]: "build_hold" for q, x, *_, state in rows
                if state == "lexical_pass" and x["path"] not in built}
    check(len(excluded) == 19)
    imports = set().union(*(axel_replay.closure(path, deps) for path in set(ids.values())))
    root, notices, rights = axel_review._rights(private, guard, sources, imports, project, old.TREE, old.DOCS)
    return ({label: (rows, pair)}, {label: ids}, {label: excluded}, root, notices, rights,
            {label: list(lanes.values())}, reports)


def readback(private, guard, project, build, lanes, prefix, sources, deps, grant, count, files):
    reports, results = {}, {}
    for lane in ("a", "b", "owner"):
        h = lanes[lane]
        check(prefix == "pairs84-")
        label = "dual84-" + project
        doc = review81.load(private, label + "-" + lane + ".json", h)
        check(doc["lane"] == lane and doc["build"] == build and doc["finished"])
        check(doc["submitted"] == doc["passed"] == count and not doc["uses"] and not doc["admitted"])
        check(doc["project"] == project and list(doc["grants"].values()) == [grant])
        root = t.private(private / (prefix + doc["engine"]))
        check(review81.load(root, "summary-" + h + ".json", h) == doc)
        key = doc["receipt"]
        rows = review81.load(root, "outcome-" + key + ".json", key)
        check(len(rows) == files and sum(len(x["ok"]) for x in rows.values()) == count)
        for path, item in rows.items():
            guard()
            check(item["source"] == sources[path][1] and item["status"] == "ok")
            check(item["engine"] == doc["engine"])
            data = t.read(root, item["output"])
            check(pin(data) == item["output"])
            if lane == "owner":
                check(set(item["native"]) == axel_replay.closure(path, deps))
                if project == "Foundation":
                    check(b"Batteries.Tactic.OpenPrivate" not in data)
        reports[lane] = doc
        results[lane] = rows
    a, b, owner = results.values()
    check(a.keys() == b.keys() == owner.keys() and len({x["engine"] for x in reports.values()}) == 3)
    verified = {}
    for path, item in a.items():
        check(item == dict(b[path], engine=item["engine"]))
        check(item["ok"] == owner[path]["ok"])
        for uid in item["ok"]:
            check(uid not in verified)
            verified[uid] = path
    return verified, reports


def export(private, guard, project, formal, suffix, vocab):
    check(suffix in ("c", "d"))
    batches, verified, excluded, root, notices, rights, evidence, reports = audit(private, guard, project)
    license_id = "MIT" if project == "MathResearch" else "Apache-2.0"
    decisions = {}
    outputs = {}
    manifests = {}
    seen = set()
    for label, (rows, r) in batches.items():
        _, hashes = paired81.g.w.packet(private, r["transport"], guard)
        pair = dict(packet=r["transport"], subset=r["subset"], producer=r["producer"], grants={})
        for kind, role in (("original", "proof_supervision"), ("source", "source_lm")):
            name = f"e-{kind}-{label}-20261222-01"
            check(hashes[name + "/manifest.json"] == r["manifests"][role])
            pair["grants"][role] = dict(manifest=r["manifests"][role],
                **{k: hashes[name + "." + k + ".json"] for k in ("parser", "rights", "rows")})
        holds = dict(excluded[label])
        passed, visible = set(), []
        for q, x, origin, file, _, _, state in rows:
            guard()
            check(origin["dependency_notices"] == notices and file["license"] == license_id)
            raw = t.read(root, file["sha256"], 4 << 20)
            check(pin(raw) == file["sha256"])
            ex, a, receipt = original_offer.render(q, raw, x, origin)
            visible.append((ex, dict(a, rights=license_id), receipt))
            uid = q["example_id"]
            if state != "lexical_pass":
                check(uid not in verified[label] and uid not in holds)
                holds[uid] = "lexical_hold"
                continue
            if uid in holds:
                continue
            check(verified[label].pop(uid) == x["path"])
            head, body = ex["input_lean"], ex["target_lean"]
            if not all(formal(v) and original_offer.clean_checked_original(v, label)
                       for v in (head, body, head + body)):
                holds[uid] = "formal_hold"
            elif a["original_sha256"] in seen:
                holds[uid] = "duplicate_text"
            else:
                seen.add(a["original_sha256"])
                passed.add(uid)
        check(not verified[label] and len(passed) + len(holds) == len(rows))
        decisions[label] = dict(ready=len(passed), selected=len(rows), holds=dict(Counter(holds.values())),
            positive=pin(encode(sorted(passed))), excluded=pin(encode(holds)))
        for data in (sorted(passed), holds):
            t.put(private, "decision84-" + pin(encode(data)) + ".json", encode(data))
        outputs[label] = (pair, visible, passed, holds)
    report = dict(project=project, lanes=LANES[project], reports=reports, evidence=evidence,
                  dependencies=rights, decisions=decisions, license=license_id,
                  grants={k: pin(encode(v)) for k, (_, v) in batches.items()},
                  teacher=None, uses=[], release=False, training=False)
    claim = t.put(private, "claims84-" + project + ".json", encode(report))
    for label, (pair, visible, passed, holds) in outputs.items():
        check(passed)
        for source in (False, True):
            guard()
            manifests[("source_" if source else "proof_") + label] = released_export.write(
                private, vocab, label, suffix, pair, visible, passed, source,
                holds=holds, license_id=license_id,
                replays=list(enumerate(evidence[label] + [rights["review"], claim])))
    return report, claim, manifests
