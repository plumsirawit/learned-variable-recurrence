"""Original-only proof and source decisions from independent compiler and owner records."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from . import axel_replay, axel_review, math_research, notation_check, foundation_definitions
from . import paired79, paired81, replay81, original_offer, released_export, transport as t
from .digest_offer import check, encode, pin

LANES = {
    "MathResearch": {
        "a": "57c033ff5ebd4f50459998253e8d339c63c0d3d497b5d6464c1cc12d1ea07d47",
        "b": "23aa3e1741005c0991ed411c120c0960473ebfe59ca41d53b40e454dba2deec6",
        "owner": "fc8fee2dfc762a9ee07db9a0db8e583ea4f8c52c0e37cfc6dfeb33eab10a12e7",
    },
    "Foundation": {
        "a": "d99bcd9df211073bd3026a89cab2ba275dc7dc67c772d96bf43ed3675f26df12",
        "b": "55f1f0ff85b6d5fef530e1dd04dbe35b3203af108b152272dbd30e88b55d8e50",
        "owner": "83bd2ad05f77317aa258acb21f2ee9daf6f5be66759d7b6c13ab29795c170570",
    },
}
F_TREE = "a33443d142521db147e102de27e2950113517e15a0366d27bbfae6f63a29416a"
NOTES = {
    "README.md": "abdac8e9ab3bd87e4bdff4e7b98aa206ea1c88677fbeac80b42b19b944c79bf1",
    "CONTRIBUTING.md": "0a63ee7b1e7e1c02511f05c6b1463065bf48ae206d4fbd05b46879200c457e1a",
    "AGENTS.md": "dcdc1e6d81f2350678ac0dc849d4ade7e4140b402ffa1efa17010355db6b7317",
}
# A project-internal alignment TODO is distinct from unresolved external code credits.
INTERNAL_LINK = "d5e24b61c27f5e0175a013f3ab1266762c877aae815b3b82fd443aef83986a67"


def load(root, name, digest):
    raw = t.read(root, name)
    check(pin(raw) == digest)
    return json.loads(raw)


def foundation_rights(private, guard, paths, imports):
    v, root, idx, notices = foundation_definitions.verified_sources(private, guard)
    check(idx == paths)
    tree = load(private, "tree81-Foundation.json", F_TREE)
    check(tree["sha"] == v["source_revision"] and not tree["truncated"])
    check(not any(x["mode"] == "160000" for x in tree["tree"]))
    blobs = {x["path"]: x for x in tree["tree"] if x["type"] == "blob"}
    for name, digest in {**paths, **NOTES}.items():
        guard()
        data = t.read(private, "notice81-" + digest) if name in NOTES else t.read(root, digest)
        check(pin(data) == digest)
        if name == "CONTRIBUTING.md":
            # Verify the Git symlink blob and its indexed destination separately.
            check(blobs[name]["mode"] == "120000" and data == b"contribute/index.md")
            check("contribute/index.md" in paths)
        else:
            check(blobs[name]["mode"] == "100644")
        check(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == blobs[name]["sha"])
        if name in imports:
            check(axel_review.covered(data) or digest == INTERNAL_LINK)
    for item in notices.values():
        check(pin(t.read(private, "notice79-" + item["notice"])) == item["notice"])
    review = t.put(private, "imports81-" + pin(encode(sorted(imports))), encode(sorted(imports)))
    return root, notices, dict(license=paths["LICENSE"], tree=F_TREE, reviewed_documents=NOTES,
        modules=len(imports), review=review, notices=notices, signals=foundation_definitions.SIGNALS,
        metamath=foundation_definitions.METAMATH)


def readback(private, guard, project, build, lanes, prefix, sources, deps, grant, count, files):
    reports, results = {}, {}
    for lane in ("a", "b", "owner"):
        h = lanes[lane]
        pilot = prefix.startswith("fcheck")
        label = ("foundation" + prefix[6:8] if pilot else "dual81-" + project)
        doc = load(private, label + "-" + lane + ".json", h)
        check(doc["lane"] == lane and doc["build"] == build and doc["finished"])
        check(doc["submitted"] == doc["passed"] == count and not doc["uses"] and not doc["admitted"])
        if pilot:
            check(doc["grant"] == grant)
        else:
            check(doc["project"] == project and list(doc["grants"].values()) == [grant])
        root = t.private(private / (prefix + doc["engine"]))
        check(load(root, ("" if pilot else "summary-") + h + ".json", h) == doc)
        key = doc["inventory" if pilot else "receipt"]
        rows = load(root, ("" if pilot else "outcome-") + key + ".json", key)
        check(len(rows) == files and sum(len(x["ok"]) for x in rows.values()) == count)
        for path, item in rows.items():
            guard()
            check(item["source"] == sources[path][1] and item["status"] == "ok")
            check(pilot or item["engine"] == doc["engine"])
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
        check(item == (b[path] if pilot else dict(b[path], engine=item["engine"])))
        check(item["ok"] == owner[path]["ok"])
        for uid in item["ok"]:
            check(uid not in verified)
            verified[uid] = path
    return verified, reports


def pilot_lanes():
    root = paired79.e.REPORTS
    first = load(root, "foundation80.json", "8dd92d07e5202f338a87dbf1d4290cc321b2a18ba95e0698d780703da05b5c5f")
    second = load(root, "intake81.json", "6343e28ac7cc4b99391427e6eb829bac93fe758d578f588c62735d8313aae5c1")
    return [(name, {k: v["pin"] for k, v in obj.items()}, build, count, files) for
            name, obj, build, count, files in [
                ("fcheck80-", first["lanes"], notation_check.notation.prior.BUILD, 33, 12),
                ("fcheck81-", second["additional_pilot"], notation_check.BUILD, 25, 8)]]
def audit(private, guard, project):
    check(project in LANES)
    is_f = project == "Foundation"
    if is_f:
        build = notation_check.BUILD
        _, origin, paths, built, _, deps = notation_check.inventory(private, guard)
        sources = {k: (origin, v) for k, v in paths.items()}
        spec, count, files = paired81.FOUNDATION, 251, 37
    else:
        build = math_research.BUILD
        _, built, sources, deps = axel_replay.library(private, guard, project, build)
        spec, count, files = paired81.RESEARCH, 301, 206
    batches = {spec[0]: paired81.selected(private, guard, spec)}
    grants = {spec[0]: replay81.PIN[project]}
    lanes = LANES[project]
    ids, reports = readback(private, guard, project, build, lanes, "pairs81-", sources,
                            deps, grants[spec[0]], count, files)
    verified = {spec[0]: ids}
    evidence = {spec[0]: list(lanes.values())}
    if is_f:
        (row,) = [r for r in paired79.BATCHES if r[1] == project]
        label = row[0]
        batches[label] = paired79.selected(private, guard, row)
        grants[label] = paired79.PREFLIGHT[label]
        verified[label], evidence[label] = {}, []
        for prefix, pins, pilot_build, n, k in pilot_lanes():
            extra, _ = readback(private, guard, project, pilot_build, pins, prefix, sources,
                                deps, grants[label], n, k)
            check(verified[label].keys().isdisjoint(extra))
            verified[label].update(extra)
            evidence[label].extend(pins[l] for l in ("a", "b", "owner"))
    for label, (rows, receipt) in batches.items():
        check(pin(encode(receipt)) == grants[label])
        expected = {q["example_id"]: x["path"] for q, x, *_, state in rows
                    if x["path"] in built and state == "lexical_pass"}
        check(expected == verified[label])
    imports = set().union(*(axel_replay.closure(path, deps)
                            for index in verified.values() for path in index.values()))
    uncertain = set()
    for path in imports:
        guard()
        base, h = sources[path]
        data = t.read(base, h)
        check(pin(data) == h)
        if not axel_review.covered(data) and not (is_f and h == INTERNAL_LINK):
            uncertain.add(path)
    excluded = {}
    accepted_imports = set()
    for label, (rows, _) in batches.items():
        holds = excluded[label] = {}
        for q, x, *_, state in rows:
            if state != "lexical_pass":
                continue
            uid = q["example_id"]
            if uid not in verified[label]:
                holds[uid] = "build_hold"
                continue
            closure = axel_replay.closure(x["path"], deps)
            if closure & uncertain:
                holds[uid] = "source_review"
                del verified[label][uid]
            else:
                accepted_imports.update(closure)
    if is_f:
        root, notices, rights = foundation_rights(private, guard, paths, accepted_imports)
    else:
        root, notices, rights = axel_review._rights(private, guard, sources, accepted_imports,
                                                   project, math_research.TREE, math_research.DOCS)
    rights["held_modules"] = len(uncertain)
    return batches, verified, excluded, root, notices, rights, evidence, reports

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
            t.put(private, "decision81-" + pin(encode(data)) + ".json", encode(data))
        outputs[label] = (pair, visible, passed, holds)
    report = dict(project=project, lanes=LANES[project], reports=reports, evidence=evidence,
                  dependencies=rights, decisions=decisions, license=license_id,
                  grants={k: pin(encode(v)) for k, (_, v) in batches.items()},
                  teacher=None, uses=[], release=False, training=False)
    claim = t.put(private, "claims81-" + project + ".json", encode(report))
    for label, (pair, visible, passed, holds) in outputs.items():
        check(passed)
        for source in (False, True):
            guard()
            manifests[("source_" if source else "proof_") + label] = released_export.write(
                private, vocab, label, suffix, pair, visible, passed, source,
                holds=holds, license_id=license_id,
                replays=list(enumerate(evidence[label] + [rights["review"], claim])))
    return report, claim, manifests
