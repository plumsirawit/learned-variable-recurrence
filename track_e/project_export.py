"""Two reproducible role views restricted to exact locally owned replayed theorems."""

from collections import Counter
import json
from pathlib import Path
import re
from . import project_owner as o, project_link as link, project_replay as pr
from . import released_export as base, original_offer, transport as t
from .digest_offer import check, encode, pin

PINS = {
    "Nyll": (
        "ebfce886d5c99b908036ade1f9aa816c0343774f1e30fba850bb5eb7a88076ee",
        "ed5c1f82db08eefbdc1d2d25911c3dfc293f8b9f0f6cd0f2fbf74211d726c727",
    ),
    "MathFinLib": (
        "656736c47a3088b97fbddf710d9c46dc007e6a484376afb0b126b206e5358458",
        "674c706f91080257f55909d233b0f518e1983ab72d69050da2cb662fe5b813cf",
    ),
    "DifferentialGeometry": (
        "48ac8fe7431b996310d3ee37590e96443c16d9d4f8ea056e1b04d85cc8037776",
        "ef93947b284f94daf81b8e6dedfbc2f18ac550f214fdb8da36aaff1b3901296f",
    ),
}


def native_grant(project, path, text, notice):
    # The root grant is independently pinned and the geometry exception is native-only.
    if not re.fullmatch(project + r"/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean", path):
        return False
    if path in notice or "/External/" in path:
        return False
    if re.search(
        r"(?i)\b(?:AGPL|LGPL|GPL|MPL|noncommercial|proprietary|no[- ]ai)\b|CC[- ]BY[- ](?:NC|SA)|no (?:commercial use|redistribution)|not (?:for|permitted for) commercial",
        text,
    ):
        return False
    if re.search(
        r"(?i)github\.com/[\w.-]+/|/ATTRIBUTION\b|third.party (?:copyright|notice)", text[:1250]
    ):
        return False
    if project == "DifferentialGeometry":
        return (
            path.split("/")[1] in {"Analysis", "Geometry", "Topology"}
            and pin(notice.encode()) == link.GEOMETRY_NOTICE
        )
    return (
        project in {"MathFinLib", "Nyll"}
        and "Copyright" in text[:1400]
        and bool(re.search("Apache[- ]2\\.0", text[:1400]))
    )


def claims(private, guard, project, expected):
    key, digest = PINS[project]
    check(key == pin(encode([project, o.OWNER, o.PAIRED, pin(Path(o.__file__).read_bytes())])))
    directory = t.private(private / ("owners-" + key))
    raw = t.read(directory, "owners-" + digest + ".json")
    check(pin(raw) == digest)
    results = json.loads(raw)
    origin, rev, _ = link.src.PROJECTS[project]
    root = t.private(private / ("upstream-" + rev))
    raw = t.read(root, "index.json")
    check(pin(raw) == link.b.INDEX[project])
    idx = json.loads(raw)

    def read(path):
        val = t.read(root, idx[path])
        check(pin(val) == idx[path])
        return val.decode()

    check("Apache License" in read("LICENSE") and "Version 2.0" in read("LICENSE"))
    notice = read("NOTICE") if "NOTICE" in idx else ""
    files = {}
    owned = {}
    for path, item in results.items():
        guard()
        check("failure" not in item and path in item["native"])
        check(pin(t.read(directory, item["output"])) == item["output"])
        for dep in item["native"]:
            if dep not in files:
                eligible = native_grant(project, dep, read(dep), notice)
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


def export(private, vocab, suffix, guard, formal, project):
    check(suffix in ("c", "d"))
    data, a, ids = o.replays(private, guard, project)
    root, owned, review = claims(private, guard, project, ids)
    check(len(owned) == a["passed"])
    receipts = [[a["engine"], a["receipt"]], list(PINS[project]), [o.PAIRED, review["review"]]]
    outputs = {}
    grants = {}
    seen = set()
    for label, rows, pair in o.grants(private, guard, project, data):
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
    result = {}
    for label, (pair, visible, passed, holds) in outputs.items():
        guard()
        check(passed and len(passed) + len(holds) == len(visible))
        for source in (False, True):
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
                replays=receipts,
                holds=holds,
                license_id="Apache-2.0",
            )
        print(project, suffix, label, len(passed), dict(Counter(holds.values())), flush=True)
    record = dict(
        project=project,
        review=review,
        roles=result,
        evidence=receipts,
        paired=o.PAIRED,
        software=pin(Path(__file__).read_bytes()),
        training=False,
        release=False,
    )
    guard()
    return record
