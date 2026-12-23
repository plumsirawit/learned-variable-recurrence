"""Check the import closure of the replayed originals. No model output or admission."""

from pathlib import Path
from collections import Counter
import json
from . import (
    extended_owner as o,
    extended_link as link,
    native_audit as n,
    extended_replay as replay,
)
from . import transport as t, original_offer
from .project_export import native_grant
import re, hashlib
from .digest_offer import check, pin, encode


TREE = "9f243049e4c81f9220cdbcf118077aec1f1040f56f2cd76ef533ba90c1a075a3"


def source_policy(private, project, root, idx, notice):
    if project == "DifferentialGeometry":
        return lambda path, text: native_grant(project, path, text, notice)
    check(project == replay.legacy.COMB)
    raw = t.read(private, "inf-tree76.json")
    check(pin(raw) == TREE)
    tree = json.loads(raw)
    check(tree["truncated"] is False and idx["LICENSE"] == replay.b.eb.ea.LICENSE)
    check(
        pin(notice.encode())
        == "bed85b5e9df506ef7d69bbcb79b94d9d3c743ee3f3093943911a34a6f353f0fe"
    )
    check(project + "/" in notice)
    blobs = {f["path"]: f for f in tree["tree"] if f["type"] == "blob"}
    check(all(k.endswith(".lean") for k in blobs if k.startswith(project + "/")))
    for name, h in idx.items():
        v = t.read(root, h)
        check(blobs[name]["mode"] == "100644" and pin(v) == h)
        check(hashlib.sha1(f"blob {len(v)}\0".encode() + v).hexdigest() == blobs[name]["sha"])

    def covered(path, text):
        if not link.src.allowed(project, path) or path in notice:
            return False
        if re.search(
            r"(?i)\b(?:AGPL|GPL|LGPL|MPL|noncommercial|proprietary|ported|no[- ]ai)\b|CC[- ]BY[- ](?:NC|SA)|third.party|adapted from|derived from|https?://",
            text,
        ):
            return False
        if re.search(r"(?i)copyright|licen[cs]e", text):
            return bool(re.search(r"Apache[- ]2\.0", text[:1400]))
        return True

    return covered


def owner_input_digest(project, owner, filename):
    """Reconstruct the creation key for exactly the frozen combinatorics receipt."""
    digest = pin(Path(filename).read_bytes())
    if (project == replay.legacy.COMB and filename == link.__file__
            and owner == "de029b8507baa19b680710763ba653749b15ba99188fbc85215f84e5852925ee"):
        # decd7db precedes the optional native argument in 7ae6163. Authenticate
        # today's reader too. The actual role join still runs with all checks.
        original = "65356225859aec3d1689172efceccac64aad69ab012ca5ab90f8363bda18956b"
        check(digest in (original, "9a0c7d3e4ace39eb3b9a22953f3c5ad290b5afe71caa4fb6c1e9684e4e208abd"))
        return original
    return digest


def claims(private, guard, project, expected, pins, owner):
    summary = t.read(private, "owners76-" + project + ".json")
    check(pin(summary) == owner)
    record = json.loads(summary)
    key, digest = record["key"], record["receipt"]
    check(record["project"] == project and record["matched"] == len(expected))
    check(
        key
        == pin(
            encode(
                [
                    project,
                    o.OWNER,
                    pins,
                    *[
                        owner_input_digest(project, owner, f)
                        for f in (
                            o.__file__,
                            o.old.__file__,
                            replay.__file__,
                            link.__file__,
                            o.receipts.__file__,
                        )
                    ],
                ]
            )
        )
    )
    directory = t.private(private / ("owners-" + key))
    check(t.read(directory, "report-" + digest + ".json") == summary)
    raw = t.read(directory, "owners-" + digest + ".json")
    check(pin(raw) == digest)
    results = json.loads(raw)
    origin, rev, _, _ = link.src.PROJECTS[project]
    if project == "DifferentialGeometry":
        _, root, idx = link.geo.index(private, guard)
    else:
        root, idx = n.index(private, guard, project)

    def read(path):
        val = t.read(root, idx[path])
        check(pin(val) == idx[path])
        return val.decode()

    check("Apache License" in read("LICENSE") and "Version 2.0" in read("LICENSE"))
    notice = read("NOTICE") if "NOTICE" in idx else ""
    policy = source_policy(private, project, root, idx, notice)
    files = {}
    owned = {}
    for path, item in results.items():
        guard()
        check("failure" not in item and path in item["native"])
        check(pin(t.read(directory, item["output"])) == item["output"])
        for dep in item["native"]:
            if dep not in files:
                eligible = policy(dep, read(dep))
                files[dep] = dict(sha256=idx[dep], green=eligible)
        for uid in item["ok"]:
            check(uid not in owned)
            owned[uid] = (path, all(files[dep]["green"] for dep in item["native"]))
    check(set(owned) == expected)
    review = dict(
        project=project,
        origin=origin,
        revision=rev,
        license=idx["LICENSE"],
        notice=idx.get("NOTICE"),
        tree=TREE if project == replay.legacy.COMB else None,
        owners=digest,
        modules=files,
        teacher=None,
        uses=[],
        release=False,
    )
    review_digest = t.put(directory, "native-" + pin(encode(review)) + ".json", encode(review))
    return (
        root,
        owned,
        dict(
            review=review_digest,
            modules=len(files),
            held=sum(not x["green"] for x in files.values()),
            license=idx["LICENSE"],
            notice=idx.get("NOTICE"),
            origin=origin,
            revision=rev,
        ),
    )


def _review(private, guard, project, pins, owner, formal):
    a, ids = o.paired(private, guard, project, pins)
    root, owned, review = claims(private, guard, project, ids, pins, owner)
    outputs = {}
    grants = {}
    seen = set()
    for i in replay.GROUPS[project]:
        spec = link.SCOPES[i]
        label = spec[0]
        rows, pair = link.linked(private, guard, spec)
        check(pin(encode(pair)) == replay.PAIRS[i])
        guard()
        grants[label] = pair
        visible = []
        passed = set()
        holds = {}
        for r in rows[0][4]["source_reviews"].values():
            o.notices(private, project, r)
        for q, x, r, f, _, _, lexical in rows:
            guard()
            check(f["license"] == "Apache-2.0" and r["license"] == review["license"])
            raw = t.read(root, f["sha256"])
            check(pin(raw) == f["sha256"])
            ex, audit, receipt = original_offer.render(q, raw, x, r)
            uid = q["example_id"]
            check(ex["example_id"] == uid)
            visible.append((ex, audit, receipt))
            if uid not in owned:
                holds[uid] = "lexical_hold" if lexical != "lexical_pass" else "build_hold"
                continue
            path, green = owned.pop(uid)
            check(path == x["path"] and lexical == "lexical_pass")
            head, body = ex["input_lean"], ex["target_lean"]
            if not green:
                holds[uid] = "dependency_hold"
            elif not all(
                formal(text) and original_offer.clean_checked_original(text, label)
                for text in (head, body, head + body)
            ):
                holds[uid] = "formal_hold"
            elif audit["original_sha256"] in seen:
                holds[uid] = "duplicate_text"
            else:
                seen.add(audit["original_sha256"])
                passed.add(uid)
        outputs[label] = (pair, visible, passed, holds)
    check(not owned and pin(encode(grants)) == a["grants"])
    decisions = {}
    for label, (_, visible, passed, holds) in outputs.items():
        check(len(passed) + len(holds) == len(visible))
        decisions[label] = dict(
            ready=len(passed),
            holds=dict(Counter(holds.values())),
            selected=len(visible),
            positive=pin(encode(sorted(passed))),
            excluded=pin(encode(holds)),
        )
        for data in (sorted(passed), holds):
            t.put(private, "audit76-" + pin(encode(data)) + ".json", encode(data))
    guard()
    return outputs, dict(
        project=project,
        dependencies=review,
        decisions=decisions,
        owner=owner,
        lanes=pins,
        uses=[],
        admitted=0,
        training_authorization=False,
        release=False,
    )


def verify(private, guard, project, pins, owner, formal):
    return _review(private, guard, project, pins, owner, formal)[1]


def export(private, guard, formal, vocab, project, digest, suffix):
    from . import released_export as base

    check(project in replay.GROUPS and suffix in ("c", "d"))
    raw = t.read(private, "claims76-" + project + ".json")
    check(pin(raw) == digest)
    expected = json.loads(raw)
    pins = expected["lanes"]
    outputs, review = _review(private, guard, project, pins, expected["owner"], formal)
    check(review == expected)
    result = {}
    for label, (pair, visible, passed, holds) in outputs.items():
        check(passed and review["decisions"][label]["ready"] == len(passed))
        for source in (False, True):
            guard()
            key = ("source_" if source else "") + label
            result[key] = base.write(
                private,
                vocab,
                label,
                suffix,
                pair,
                visible,
                passed,
                source,
                replays=[
                    ["first", pins[0]],
                    ["second", pins[1]],
                    ["owner", review["owner"]],
                    ["imports", review["dependencies"]["review"]],
                    ["claims", digest],
                ],
                holds=holds,
                license_id="Apache-2.0",
            )
    return result
