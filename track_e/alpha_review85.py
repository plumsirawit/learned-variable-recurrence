"""Reconcile local AlphaCentauri verification. No grants to a training snapshot."""

from collections import Counter
import json
from . import alpha_replay85 as run, transport as t, original_offer
from .digest_offer import check, pin, encode

LANES = {
    "a": "d8460f9cafcde0c13937ccc1bf52e9a87ac2a416bb7e45f3793729cfcd0c96f2",
    "b": "b13b4986fb2d842ae170f2a9ad4e29ba4041fb6b8260d352445878478d76f7ed",
    "owner": "ad8348736c2914033e6c13bb58af59e4d393acd66a8358d06bdc530454fbea77",
}


def read(root, name, expected):
    raw = t.read(root, name)
    check(pin(raw) == expected)
    return json.loads(raw)


def audit(private, guard, formal):
    _, root, idx, built, _, _ = run.inventory(private, guard)
    rows, grant = run.grants.selected(private, guard)
    reports, results = {}, {}
    for lane, h in LANES.items():
        guard()
        doc = read(private, "alphahost85-" + lane + ".json", h)
        check(doc["finished"] and doc["submitted"] == doc["passed"] == 16)
        check(doc["build"] == run.BUILD and doc["lane"] == lane)
        check(doc["grant"] == pin(encode(grant)) and doc["statuses"] == {"ok": 7})
        check(not doc["uses"] and not doc["admitted"] and not doc["training_authorization"])
        base = t.private(private / ("alphacheck85-" + doc["engine"]))
        check(read(base, h + ".json", h) == doc)
        key = doc["inventory"]
        items = read(base, key + ".json", key)
        check(len(items) == 7)
        for path, item in items.items():
            guard()
            check(item["source"] == idx[path] and item["status"] == "ok" and path in built)
            check(pin(t.read(base, item["output"])) == item["output"])
        reports[lane] = doc
        results[lane] = items
    check(len({r["engine"] for r in reports.values()}) == 3)
    check(results["a"] == results["b"] and results["a"].keys() == results["owner"].keys())
    verified = {}
    for path, row in results["a"].items():
        check(row["ok"] == results["owner"][path]["ok"])
        for uid in row["ok"]:
            check(uid not in verified)
            verified[uid] = path
    check(len(verified) == 16)
    holds, passed, seen = {}, set(), set()
    for q, x, src, file, _, _, state in rows:
        guard()
        check(src["references"] == idx["references.yml"] and src["contribution_review"] == idx["AGENTS.md"])
        uid = q["example_id"]
        check(uid not in holds and uid not in passed)
        if state != "lexical_pass":
            holds[uid] = "lexical"
        elif x["path"] not in built:
            holds[uid] = "build"
        else:
            check(verified.pop(uid) == x["path"])
            raw = t.read(root, file["sha256"])
            check(pin(raw) == file["sha256"])
            ex, audit, _ = original_offer.render(q, raw, x, src)
            head, body = ex["input_lean"], ex["target_lean"]
            if not all(formal(v) and original_offer.clean_checked_original(v, run.grants.SPEC[0])
                       for v in (head, body, head + body)):
                holds[uid] = "formal"
            elif audit["original_sha256"] in seen:
                holds[uid] = "duplicate"
            else:
                seen.add(audit["original_sha256"])
                passed.add(uid)
    check(not verified and len(passed) + len(holds) == len(rows))
    for data in (holds, sorted(passed)):
        t.put(private, "alpha85-" + pin(encode(data)) + ".json", encode(data))
    guard()
    return dict(grant=grant, lanes=LANES, reports=reports, holds=dict(Counter(holds.values())),
                formal_pass=len(passed), verified=16, positive=pin(encode(sorted(passed))),
                excluded=pin(encode(holds)), pending="dependency review", admitted=0,
                training_authorization=False, release=False, uses=[])
