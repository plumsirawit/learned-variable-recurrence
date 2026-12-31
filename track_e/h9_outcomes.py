"""Check H9 geometry receipt identities before compiled-owner verification."""

import json

from . import project_receipts, replay88, transport
from .digest_offer import check, pin, encode

ENGINE = "15b43f15f9bdc556d268d9a8008290da32195266a6f6adbbc5c07b934d2753eb"
GRANTS = "1bbd5e5adebfe4f8338027a049c3719f331b17321dadac044a51e3453d8bfb56"
PROJECT = "DifferentialGeometry"


def lane(private, guard, order, expected):
    guard()
    check(order in ("a", "b"))
    raw = transport.read(private, f"summaryH9-g{order}.json")
    check(pin(raw) == expected)
    item = json.loads(raw)
    check(item["project"] == PROJECT and item["lane"] == order)
    check(item["engine"] == ENGINE and item["grants"] == GRANTS)
    check(item["inventory"]["registry"] == replay88.REGISTRY)
    check(item["selected"] == 3493 and item["submitted"] == 1537)
    check(sum(item["files"].values()) == 457)
    counts = {
        k: dict(
            selected=sum(v.values()),
            counts=dict(requires_replay=v.get("requires_replay", 0)),
        )
        for k, v in item["coverage"].items()
    }
    data = dict(project_builds={PROJECT: item["inventory"]}, coverage={PROJECT: counts})
    ids = project_receipts.verify(private, guard, data, item)
    guard()
    return item, ids


def compare(private, guard, pins):
    check(len(pins) == 2)
    (a, first), (b, second) = [
        lane(private, guard, k, p) for k, p in zip("ab", pins, strict=True)
    ]
    check(dict(a, lane="b") == b and first == second)
    return dict(
        project=PROJECT,
        pins=pins,
        outcomes=a["receipt"],
        grants=GRANTS,
        files=a["files"],
        submitted=a["submitted"],
        passed=a["passed"],
        matched_ids=pin(encode(sorted(first))),
        pending=a["submitted"] - a["passed"],
        coverage=a["coverage"],
        uses=[],
        admitted=0,
        training_authorization=False,
        release=False,
    )
