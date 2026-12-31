"""Reconcile independent screening33 source receipts, retaining every incomplete file."""

import json
from . import project_receipts, replay88 as replay, transport as t
from .digest_offer import check, pin, encode


def compare(private, guard, project, pins):
    check(project in replay.GROUPS and len(pins) == 2)
    name = "n" if project == "Nyll" else "g"
    summaries = []
    results = []
    for lane, expected in zip("ab", pins, strict=True):
        guard()
        raw = t.read(private, f"summary88-{name}{lane}.json")
        check(pin(raw) == expected)
        item = json.loads(raw)
        check(item["project"] == project and item["lane"] == lane)
        check(item["inventory"]["registry"] == replay.REGISTRY)
        counts = {k: dict(selected=sum(v.values()), counts=dict(
            requires_replay=v.get("requires_replay", 0))) for k, v in item["coverage"].items()}
        data = dict(project_builds={project: item["inventory"]}, coverage={project: counts})
        results.append(project_receipts.verify(private, guard, data, item))
        summaries.append(item)
    a, b = summaries
    check(dict(a, lane="b") == b and results[0] == results[1])
    return dict(project=project, pins=pins, outcomes=a["receipt"], grants=a["grants"],
                files=a["files"], submitted=a["submitted"], passed=a["passed"],
                matched_ids=pin(encode(sorted(results[0]))), pending=a["submitted"]-a["passed"],
                coverage=a["coverage"], uses=[], admitted=0, training_authorization=False,
                release=False)
