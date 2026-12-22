"""Check per-file receipts against pinned lane summaries before any separate export."""

from collections import Counter
import json
from . import transport as t
from .digest_offer import check, encode, pin


def verify(private, guard, data, receipt):
    project = receipt["project"]
    lane = receipt["lane"]
    check(lane in ("a", "b") and not receipt["uses"] and receipt["admitted"] == 0)
    inventory = data["project_builds"][project]
    check(receipt["library"] == inventory["matched_inventory"])
    counts = data["coverage"][project].values()
    check(receipt["submitted"] == sum(r["counts"]["requires_replay"] for r in counts))
    check(receipt["selected"] == sum(r["selected"] for r in counts))
    digest = receipt["receipt"]
    folder = private / (
        "project-checks-" + pin(encode([receipt["engine"], lane, inventory, receipt["grants"]]))
    )
    check(json.loads(t.read(folder, "summary-" + digest + ".json")) == receipt)
    raw = t.read(folder, "outcome-" + digest + ".json")
    check(pin(raw) == digest)
    rows = json.loads(raw)
    ids = [x for row in rows.values() for x in row["ok"]]
    check(len(ids) == len(set(ids)) == receipt["passed"] <= receipt["submitted"])
    check(Counter(r["status"] for r in rows.values()) == receipt["files"])
    for path, entry in rows.items():
        guard()
        if entry["status"] in ("ok", "partial"):
            marker = pin(encode([path, entry["request"]])) + ".json"
            check(
                entry == json.loads(t.read(folder, marker))
                and entry["engine"] == receipt["engine"]
            )
        else:
            check(not entry["ok"])
    return set(ids)


def same(first, second):
    check(first["lane"] == "a" and second["lane"] == "b" and dict(first, lane="b") == second)
    check(first["passed"] == first["submitted"] and set(first["files"]) == {"ok"})


def paired(private, guard, data, first, second):
    guard()
    check(first.keys() == second.keys() == data["project_builds"].keys())
    seen = set()
    for project, a in first.items():
        b = second[project]
        same(a, b)
        check(a["project"] == project)
        ids = verify(private, guard, data, a)
        check(ids == verify(private, guard, data, b) and seen.isdisjoint(ids))
        seen.update(ids)
    guard()
    return dict(
        unique_examples=len(seen),
        files=sum(r["files"]["ok"] for r in first.values()),
        first=first,
        second=second,
        admitted=0,
        uses=[],
        release=False,
        training_authorization=False,
    )
