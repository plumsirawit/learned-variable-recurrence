"""Original-only audit of pinned Axel projects. Neither permissions nor coverage inferred across projects."""

from collections import Counter
from pathlib import Path
import hashlib
import json
import re
from . import axel_replay as replay, paired79 as g, transport as t
from . import released_export, original_offer
from .digest_offer import check, encode, pin

PROJECT = "ExactOverlaps"
BUILD = "2387059db0716c53feceee9600cdd54f74969f32f3239c6103821d5f6db1af23"
TREE = "d5a9daa05fb1da32840527f8e4d5eccfaf79d5a8e8950078e98a5f18d535dd30"
LANES = {
    "a": "64ee7523e37383b79e46f75112fdeea53d2480a74890f7d16cec24d44fe086aa",
    "b": "280fce0aa40fc3f557d0a038f8efb1b0d7fc3b3847a9cbd8bfbd6cf44298bbd7",
    "owner": "fbc6267b5ee107d9dd1f87975cae2f036369dacc156e815fe67404ef5366f23e",
}


def readback(private, guard):
    _, built, sources, deps = replay.library(private, guard, PROJECT, BUILD)
    claims = {}
    for lane, digest in LANES.items():
        raw = t.read(private, "dual79-" + PROJECT + "-" + lane + ".json")
        check(pin(raw) == digest)
        doc = json.loads(raw)
        check(doc["lane"] == lane and doc["build"] == BUILD and doc["project"] == PROJECT)
        check(
            doc["finished"]
            and doc["passed"] == doc["submitted"] == 195
            and doc["outcomes"] == {"ok": 111}
        )
        root = t.private(private / ("axel-check-" + doc["engine"]))
        check(t.read(root, "summary-" + digest + ".json") == raw)
        data = t.read(root, "outcome-" + doc["receipt"] + ".json")
        check(pin(data) == doc["receipt"])
        items = json.loads(data)
        check(len(items) == doc["files"])
        for path, item in items.items():
            guard()
            check(item["engine"] == doc["engine"] and item["source"] == sources[path][1])
            check(
                path in built
                and item["status"] == "ok"
                and pin(t.read(root, item["output"])) == item["output"]
            )
            if lane == "owner":
                check(set(item["native"]) == replay.closure(path, deps))
        claims[lane] = (doc, items)
    a, b, owner = claims.values()
    check(a[0]["grants"] == b[0]["grants"] == owner[0]["grants"])
    check(a[1].keys() == b[1].keys() == owner[1].keys())
    ids = {}
    imports = set()
    for path, item in a[1].items():
        check(item == dict(b[1][path], engine=item["engine"]))
        check(item["ok"] == owner[1][path]["ok"])
        imports.update(owner[1][path]["native"])
        for uid in item["ok"]:
            check(uid not in ids)
            ids[uid] = path
    check(len(ids) == 195 and len(imports) == 318)
    return sources, imports, ids, a[0]["grants"]


def covered(raw):
    return not re.search(
        r"(?i)\b(?:AGPL|GPL|LGPL|MPL|noncommercial|proprietary|ported|no[- ]ai)\b|CC[- ]BY[- ](?:NC|SA|ND)|third.party|adapted from|derived from|https?://|copyright|licen[cs]e|no (?:commercial use|redistribution)",
        raw.decode(),
    )


def rights(private, guard, sources, imports):
    return _rights(private, guard, sources, imports, PROJECT, TREE, {})


def _rights(private, guard, sources, imports, project, tree_pin, docs):
    raw = t.read(private, "tree79-" + project + ".json")
    check(pin(raw) == tree_pin)
    tree = json.loads(raw)
    check(tree["truncated"] is False and tree["sha"] == g.e.c.PROJECTS[project][1])
    blobs = {x["path"]: x for x in tree["tree"] if x["type"] == "blob"}
    other = {k for k in blobs if k.startswith("formal/") and not k.endswith(".lean")}
    check(other == {k for k in docs if k.startswith("formal/")})
    for path, digest in docs.items():
        guard()
        data = t.read(private, "note80-" + digest)
        check(pin(data) == digest and blobs[path]["mode"] == "100644")
        check(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == blobs[path]["sha"])
    check(not any(v["mode"] == "160000" for v in tree["tree"] if v["path"].startswith("formal/")))
    root = next(iter(sources.values()))[0]
    license_hash = g.e.c.MIT
    for path, h in [("LICENSE", license_hash)] + [
        ("formal/" + k, sources[k][1]) for k in sorted(imports)
    ]:
        guard()
        raw = t.read(root, h, 4 << 20)
        check(pin(raw) == h and blobs[path]["mode"] == "100644")
        check(hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == blobs[path]["sha"])
        if path != "LICENSE":
            check(covered(raw))
    deps = g.e.inventory(private, guard, "wide")["cache"]["dependencies"]
    notices = {}
    for k, v in deps.items():
        guard()
        check(v["license"] in ("MIT", "Apache-2.0") and not v["uses"])
        notice = v["notice_sha256"]
        check(pin(t.read(private, "notice79-" + notice)) == pin(v["notice"].encode()) == notice)
        notices[k] = dict(
            license=v["license"], notice=notice, revision=v["package"]["revision"], uses=[]
        )
    check(len(notices) == 9)
    digest = pin(encode(sorted(imports)))
    t.put(private, "native79-" + digest + ".json", encode(sorted(imports)))
    return (
        root,
        notices,
        dict(
            license=license_hash, tree=tree_pin, modules=len(imports), review=digest, notices=notices,
            **({"reviewed_documents": docs} if docs else {}),
        ),
    )


def review(private, guard, formal, suffix=None, vocab=None):
    sources, imports, verified, grants = readback(private, guard)
    root, notices, rights_report = rights(private, guard, sources, imports)
    rows = [g.e.EXPANSION, *[r for r in g.BATCHES if r[1] == PROJECT]]
    return _decide(private, guard, formal, suffix, vocab, verified, grants, imports, root,
                   notices, rights_report, rows, PROJECT, BUILD, LANES, {}, "79")


def _decide(private, guard, formal, suffix, vocab, verified, grants, imports, root,
            notices, rights_report, groups, project, build, lanes, excluded, version):
    check(set(verified).isdisjoint(excluded))
    check({row[0] for row in groups} == grants.keys())
    decisions = {}
    seen = set()
    manifests = {}
    outputs = {}
    for row in groups:
        check(project == "ExactOverlaps" or row[1] == project)
        label = row[0]
        rows, r = g.selected(private, guard, row)
        check(pin(encode(r)) == grants[label])
        _, hashes = g.g.w.packet(private, r["transport"], guard)
        pair = dict(packet=r["transport"], subset=r["subset"], producer=r["producer"], grants={})
        for kind, role in (("original", "proof_supervision"), ("source", "source_lm")):
            name = f"e-{kind}-{label}-20261222-01"
            pair["grants"][role] = dict(
                manifest=r["manifests"][role],
                **{k: hashes[name + "." + k + ".json"] for k in ("parser", "rights", "rows")},
            )
        holds = {}
        passed = set()
        all_rows = []
        for q, x, origin, file, _, _, lexical in rows:
            guard()
            check(origin["dependency_notices"] == notices and file["license"] == "MIT")
            raw = t.read(root, file["sha256"], 4 << 20)
            check(pin(raw) == file["sha256"])
            ex, a, receipt = original_offer.render(q, raw, x, origin)
            all_rows.append((ex, dict(a, rights=file["license"]), receipt))
            uid = q["example_id"]
            if lexical != "lexical_pass":
                check(uid not in verified)
                holds[uid] = "lexical_hold"
                continue
            if uid in excluded:
                holds[uid] = excluded.pop(uid)
                continue
            check(verified.pop(uid) == x["path"] and x["path"] in imports)
            head, body = ex["input_lean"], ex["target_lean"]
            if not all(
                formal(v) and original_offer.clean_checked_original(v, label)
                for v in (head, body, head + body)
            ):
                holds[uid] = "formal_hold"
            elif a["original_sha256"] in seen:
                holds[uid] = "duplicate_text"
            else:
                seen.add(a["original_sha256"])
                passed.add(uid)
        check(len(passed) + len(holds) == len(rows))
        decisions[label] = dict(
            ready=len(passed),
            selected=len(rows),
            holds=dict(Counter(holds.values())),
            positive=pin(encode(sorted(passed))),
            excluded=pin(encode(holds)),
        )
        for data in (sorted(passed), holds):
            t.put(private, "decision" + version + "-" + pin(encode(data)) + ".json", encode(data))
        outputs[label] = (pair, all_rows, passed, holds)
    check(not verified and not excluded)
    report = dict(
        lanes=lanes,
        build=build,
        dependencies=rights_report,
        decisions=decisions,
        grants=grants,
        teacher=None,
        uses=[],
        release=False,
        training=False,
    )
    digest = t.put(private, "claims" + version + "-" + project + ".json", encode(report))
    if suffix is not None:
        check(suffix in ("c", "d") and vocab)
        for label, (pair, visible, passed, holds) in outputs.items():
            check(passed)
            for source in (False, True):
                guard()
                manifests[("source_" if source else "") + label] = released_export.write(
                    private,
                    vocab,
                    label,
                    suffix,
                    pair,
                    visible,
                    passed,
                    source,
                    holds=holds,
                    license_id="MIT",
                    replays=[
                        *lanes.items(),
                        ("imports", rights_report["review"]),
                        ("claims", digest),
                    ],
                )
    return digest, decisions, manifests
