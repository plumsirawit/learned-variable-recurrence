"""Closed synthetic subset-receipt rehearsal. No production admission or benchmark reader."""

from collections import Counter
from dataclasses import dataclass
from .wire import HASH, exact, identity, matches, require

PROFILE = "synthetic-independent-subset/1"
SCOPE = "mock-proof-supervision"


@dataclass(frozen=True)
class ExternalPins:
    # Independent simulated owner channel, never derived from a producer-supplied receipt.
    request: str
    receipt: str
    custodian: str
    coverage: str
    policy: str
    method: str
    epoch: int
    starts: int
    ends: int


def verify_mock(request, decision, pins, now):
    """All identifiers belong to the closed synthetic namespace. Reject additional fields."""
    exact(request, "profile scope batch producer consumer render rights candidates")
    exact(
        decision,
        "profile scope request custodian coverage policy method issued expires epoch approved subset audit_complete",
    )
    require(
        request["profile"] == decision["profile"] == PROFILE
        and request["scope"] == decision["scope"] == SCOPE,
        "fixture",
    )
    require(
        identity(request) == pins.request == decision["request"]
        and identity(decision) == pins.receipt,
        "external_binding",
    )
    require(
        all(
            matches(HASH, d[k])
            for d, names in [
                (request, ("batch", "producer", "consumer", "render", "rights")),
                (decision, ("request", "custodian", "coverage", "policy", "method", "subset")),
            ]
            for k in names
        ),
        "pins",
    )
    require(
        all(decision[k] == getattr(pins, k) for k in ("custodian", "coverage", "policy", "method")),
        "authority",
    )
    require(
        type(pins.epoch) == type(decision["epoch"]) == int and pins.epoch == decision["epoch"] >= 0,
        "epoch",
    )
    require(
        all(
            type(t) == int
            for t in (pins.starts, pins.ends, decision["issued"], decision["expires"], now)
        )
        and pins.starts
        <= decision["issued"]
        <= now
        < decision["expires"]
        <= pins.ends
        <= pins.starts + 7 * 86400,
        "window",
    )
    require(decision["audit_complete"] is True, "incomplete")
    rows = request["candidates"]
    require(type(rows) == list and 0 < len(rows) <= 5000, "capacity")
    lookup = {}
    for row in rows:
        exact(row, "handle family content origin context")
        h = row["handle"]
        require(
            type(h) == str
            and h.startswith("mock-")
            and matches(HASH, h[5:])
            and h not in lookup
            and all(matches(HASH, row[k]) for k in ("family", "content", "origin", "context")),
            "candidate",
        )
        lookup[h] = row
    handles = decision["approved"]
    require(
        type(handles) == list
        and all(type(h) == str and h in lookup for h in handles)
        and handles == sorted(set(handles)),
        "subset",
    )
    families = Counter(lookup[h]["family"] for h in handles)
    totals = Counter(r["family"] for r in rows)
    require(all(n == totals[f] for f, n in families.items()), "split_family")
    # The digest covers the exact reviewed contents as well as handles and purpose.
    expected = identity([pins.request, SCOPE, [lookup[h] for h in handles]])
    require(expected == decision["subset"], "subset_digest")
    # Never return an admission, allowlist or row payload to a training path.
    return dict(fixture=True, selected=len(handles), families=len(families), eligible=0, uses=[])


def fixture():
    def h(n):
        return identity(["synthetic", n])

    rows = [
        dict(
            handle="mock-" + h(i),
            family=h(i // 2),
            content=h(10 + i),
            origin=h(20 + i),
            context=h(30 + i),
        )
        for i in range(6)
    ]
    req = dict(
        profile=PROFILE,
        scope=SCOPE,
        batch=h("batch"),
        producer=h("producer"),
        consumer=h("consumer"),
        render=h("render"),
        rights=h("rights"),
        candidates=rows,
    )
    keep = sorted(rows[:4], key=lambda r: r["handle"])
    decision = dict(
        profile=PROFILE,
        scope=SCOPE,
        request=identity(req),
        custodian=h("custodian"),
        coverage=h("coverage"),
        policy=h("policy"),
        method=h("implementation"),
        issued=100,
        expires=500,
        epoch=3,
        audit_complete=True,
        approved=[r["handle"] for r in keep],
        subset=identity([identity(req), SCOPE, keep]),
    )
    pins = ExternalPins(
        identity(req),
        identity(decision),
        h("custodian"),
        h("coverage"),
        h("policy"),
        h("implementation"),
        3,
        90,
        550,
    )
    return req, decision, pins
