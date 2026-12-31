"""Synthetic-only evaluation rehearsal. No real exclusion authority, inputs, models or execution."""

from dataclasses import dataclass, replace
from collections import Counter
import json
from .release import stamp

LIMITS = dict(attempts=16, tokens=4096, ms=90000)
ARMS = ("symbolic", "model", "hybrid")
CHECKS = ("rights", "sealed", "exposure", "dependency", "similarity", "identity")
PREFIX = "fixture/"
CHANNELS = (
    "pretraining",
    "tokenizer",
    "supervision",
    "retrieval",
    "teacher",
    "prior_dev",
    "reserve",
    "unresolved",
)


def fake(value):
    return PREFIX + stamp(value)


@dataclass(frozen=True)
class Task:
    family: str
    source: str
    target: str
    component: str
    environment: str
    checks: tuple
    dependencies: tuple = ()


def task(i):
    fields = [fake([k, i]) for k in ("family", "source", "type", "component")]
    return Task(*fields, fake("environment"), tuple((k, True) for k in CHECKS))


def freeze(tasks, exposed, run):
    if (
        not tasks
        or set(exposed) != set(CHANNELS)
        or not run.startswith(PREFIX)
        or any(not isinstance(x, frozenset) for x in exposed.values())
    ):
        raise ValueError("inventory")
    known = set().union(*exposed.values())
    seen = set()
    for r in tasks:
        keys = {r.family, r.source, r.target, r.component}
        if len(keys) != 4 or any(
            not v.startswith(PREFIX) or len(v) != len(PREFIX) + 64
            for v in keys | {r.environment} | set(r.dependencies)
        ):
            raise ValueError("synthetic only")
        if len(r.checks) != len(CHECKS) or any(
            k != name or ok is not True for (k, ok), name in zip(r.checks, CHECKS, strict=True)
        ):
            raise ValueError("check")
        if (keys & (known | seen)) or set(r.dependencies) & known:
            raise ValueError("overlap")
        seen.update(keys)
    if any(set(t.dependencies) & seen for t in tasks):
        raise ValueError("within panel")
    return fake(
        dict(
            tasks=[vars(r) for r in tasks],
            exposures={k: sorted(v) for k, v in exposed.items()},
            run=run,
            limits=LIMITS,
            arms=ARMS,
            uses=[],
            synthetic=True,
        )
    )


@dataclass(frozen=True)
class Attempt:
    tokens: int
    ms: int
    result: str
    original: str = ""
    fresh: str = ""
    artifact: str = ""


def score(row, attempts):
    if not attempts:
        raise ValueError("missing task")
    cost = Counter()
    terminal = None
    seen = set()
    for a in attempts:
        if terminal or type(a.tokens) != int or type(a.ms) != int or a.tokens < 0 or a.ms < 0:
            raise ValueError("protocol")
        if a.result not in {
            "closed",
            "rejected",
            "timeout",
            "error",
            "duplicate",
        } or not a.artifact.startswith(PREFIX):
            raise ValueError("outcome")
        if a.artifact in seen and a.result != "duplicate":
            raise ValueError("uncharged duplicate")
        if a.result == "duplicate" and a.artifact not in seen:
            raise ValueError("novel duplicate")
        seen.add(a.artifact)
        cost.update(attempts=1, tokens=a.tokens, ms=a.ms)
        cost[a.result] += 1
        if any(cost[k] > v for k, v in LIMITS.items()):
            raise ValueError("budget exceeded")
        if a.result == "closed":
            if a.original != row.target or a.fresh != row.target or a.tokens < 1:
                raise ValueError("false credit")
            terminal = "closed"
        elif a.original or a.fresh:
            raise ValueError("orphan result")
        elif a.result == "timeout" or any(cost[k] == v for k, v in LIMITS.items()):
            terminal = "exhausted"
    return dict(success=terminal == "closed", cost=cost)


def paired(panel, events):
    if set(events) != set(ARMS) or any(
        set(records) != {t.family for t in panel} for records in events.values()
    ):
        raise ValueError("unmatched")
    result = {}
    base = set()
    for arm in ARMS:
        totals = Counter()
        wins = set()
        for t in panel:
            info = score(t, events[arm][t.family])
            totals.update(info["cost"])
            if info["success"]:
                wins.add(t.family)
        if arm == "symbolic":
            base = wins
        result[arm] = dict(
            successes=len(wins), cost=totals, gains=len(wins - base), losses=len(base - wins)
        )
    return result


def exercise():
    panel = [task(i) for i in range(512)]
    register = {k: frozenset({fake(k)}) for k in CHANNELS}
    run = fake("run")
    digest = freeze(panel, register, run)
    invalid = Counter()

    def reject(label, fn, *args):
        try:
            fn(*args)
        except ValueError:
            invalid[label] += 1
        else:
            raise ValueError("failed negative " + label)

    t = panel[0]
    for k in CHANNELS:
        bad = dict(register)
        bad[k] = frozenset({t.component})
        reject("exposure", freeze, panel, bad, run)
    for k in CHECKS:
        for bad in (False, None, 1):
            neg = replace(t, checks=tuple((name, bad if name == k else True) for name in CHECKS))
            reject("unconfirmed", freeze, [neg], register, run)
    for key in ["target", "component", "family", "source"]:
        reject("duplicate", freeze, [t, replace(panel[1], **{key: getattr(t, key)})], register, run)
    reject("dependency", freeze, [t, replace(panel[1], dependencies=(t.target,))], register, run)
    reject("dependency", freeze, [replace(t, dependencies=(fake("reserve"),))], register, run)
    reject("live", freeze, [replace(t, source="live")], register, run)
    reject("missing", freeze, panel, {}, run)
    p = Attempt(4, 100, "rejected", artifact=fake("a"))
    d = replace(p, result="duplicate")
    good = Attempt(1, 5, "closed", t.target, t.target, fake("b"))
    for a in (
        [p, p],
        [d],
        [good, p],
        [replace(good, fresh="")],
        [replace(good, original="")],
        [replace(p, tokens=-1)],
        [replace(p, tokens=True)],
        [replace(p, ms=90001)],
        [replace(p, tokens=4097)],
        [replace(p, tokens=4096), good],
        [replace(p, ms=90000), good],
        [p] + [d] * 15 + [good],
        [replace(p, result="timeout"), good],
        [],
    ):
        reject("invalid_attempt", score, t, a)
    for k, v in LIMITS.items():
        sample = [p] + [d] * 14 + [good] if k == "attempts" else [replace(good, **{k: v})]
        if not score(t, sample)["success"]:
            raise ValueError("boundary")
    events = {k: {} for k in ARMS}
    for i, r in enumerate(panel):
        for j, arm in enumerate(ARMS):
            events[arm][r.family] = [p, d, replace(p, result="error", artifact=fake("c"))]
            if i % 3 == j:
                events[arm][r.family].append(replace(good, original=r.target, fresh=r.target))
    result = paired(panel, events)
    events["model"].pop(t.family)
    reject("missing_arm", paired, panel, events)
    return dict(
        schema="synthetic-only",
        identity=digest,
        limits=LIMITS,
        synthetic_families=len(panel),
        negatives=invalid,
        boundaries=3,
        synthetic_results=result,
        real_uses=[],
        approval=False,
    )


if __name__ == "__main__":
    print(json.dumps(exercise(), indent=2))
