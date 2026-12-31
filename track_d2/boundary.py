"""Answer-blind action-boundary check in the pinned verifier. No student use."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from .corpus import sha
from .f2_data import goal
from . import boundary_build, initial
from .frontier import digest
from .night import active, OUT
from .policy_v4 import binding
from .projection import traces
from .release import stamp
from .release_audit import write
from .replay import LEAN, LIBS, runtime

BIN = OUT / "boundary1/boundary"
BUILD = "55bdb22ffd279b54be1df214706c7f03903d7d9c47305708002a51e20e7849bd"
SRC = "bd07670ec9832cf6bf5ae0f8e8cf82e6b6261008719b67994c71ea094e346059"


def probe(text, name, count=1):
    active()
    if not text or "\x00" in text or sha(BIN) != BUILD:
        raise ValueError("source")
    try:
        r = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=100", "--", str(BIN)],
            env=dict(
                LEAN_SYSROOT=str(LEAN.parent.parent),
                LEAN_PATH=LIBS,
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
                LEAN_NUM_THREADS="1",
            ),
            cwd=OUT,
            input=text,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        return "timeout", None
    if r.returncode:
        return (
            "resource" if r.returncode < 0 or "failed to create thread" in r.stderr else "error"
        ), None
    lines = r.stdout.split("\n")
    if r.stderr or lines[-2:] != ["D2_UNSOLVED", ""]:
        return "unclean", None
    events = [
        json.loads(l.removeprefix("D2_BOUNDARY "))
        for l in lines[:-2]
        if l.startswith("D2_BOUNDARY ")
    ]
    if len(events) != 1:
        return "missing_or_ambiguous", None
    ev = events[0]
    if ev["name"] != name and not ev["name"].endswith("." + name):
        return "name", None
    display = ev["before"].strip()
    if ev["goals"] != count or not goal(display):
        return "filter", None
    return "ok", digest(display)


def controls():
    prefix = "import Init\nnamespace A\ntheorem t : True ∧ True := by\n  "
    two = prefix + "constructor\n  "
    one = two + "· trivial\n  "
    if not (
        probe(prefix, "A.t") == ("ok", digest("⊢ True ∧ True"))
        and probe(two, "t", 2) == ("ok", digest("case left\n⊢ True\ncase right\n⊢ True"))
        and probe(two, "t") == ("filter", None)
        and probe(one, "A.t") == ("ok", digest("case right\n⊢ True"))
        and probe(one, "u") == ("name", None)
        and probe(one + "trivial\n  ", "t") == ("error", None)
        and probe(prefix + "missingXX\n  ", "t") == ("error", None)
    ):
        raise ValueError("controls")
    return 7


def population():
    if digest(boundary_build.source()) != SRC or sha(BIN) != BUILD:
        raise ValueError("probe")
    link, items = initial.roster()
    h, chains = traces()
    members = {u for u, v in items.items() if v[3] > 1}
    order = sorted(
        ((u, i) for u in members for i in range(len(chains[u]["steps"]))),
        key=lambda t: stamp(["prefix", *t]),
    )
    if link != h or len(order) != 5293 or len(members) != 1665:
        raise ValueError("cohort")
    return link, items, chains, order


def tasks(items, chains, order):
    ids = sorted(set(u for u, i in order))
    verified = {u: (name, raw) for u, name, raw, end, n, ref in initial.prepare(items, ids)}
    for u, i in order:
        name, raw = verified[u]
        step = chains[u]["steps"][i]
        pos = items[u][0] + step["start"]
        stop = items[u][0] + step["end"]
        if raw[pos:stop] != step["action"].encode() or not step["incoming"]:
            raise ValueError("action")
        yield (u, i, name, raw, pos, len(step["incoming"]), digest(step["before"]))


def audit(task):
    u, i, name, raw, pos, count, ref = task
    text = raw[:pos].decode()
    status, observed = probe(text, name, count)
    if status == "ok":
        status = "matched" if observed == ref else "different"
    return dict(
        parent=u,
        index=i,
        goals=count,
        status=status,
        expected=ref,
        observed=observed,
        prefix=digest(text),
    )


def spec(link):
    return dict(
        **binding(),
        chain=link,
        tests=7,
        probe=BUILD,
        lean_source=SRC,
        code=sha(Path(__file__)),
        initial=sha(Path(initial.__file__)),
        uses=[],
        release_approved=False
    )


def verify(label, pin, order):
    folder = OUT / label
    path = folder / "receipt.json"
    r = json.loads(path.read_bytes())
    records = folder / "rows.jsonl"
    if (
        any(r[k] != v for k, v in pin.items())
        or r["order"] != stamp(order)
        or r["rows"] != sha(records)
        or r["requested"] != len(order)
    ):
        raise ValueError("receipt")
    with records.open() as f:
        rows = list(map(json.loads, f))
    if [(r["parent"], r["index"]) for r in rows] != order or Counter(
        r["status"] for r in rows
    ) != r["counts"]:
        raise ValueError("coverage")
    return sha(path), rows


def main(label):
    active()
    runtime()
    if label not in {"bound_pilot", "bound_rest"} or controls() != 7:
        raise ValueError("scope")
    root = OUT / label
    root.mkdir(mode=0o700)
    link, items, chains, order = population()
    pin = spec(link)
    if label == "bound_rest":
        _, pilot = verify("bound_pilot", pin, order[:64])
        if not any(r["index"] and r["status"] == "matched" for r in pilot):
            raise ValueError("pilot")
        order = order[64:]
    else:
        order = order[:64]
    pin.update(order=stamp(order), requested=len(order))
    write(root / "spec.json", pin)
    rows = root / "rows.jsonl"
    counts = Counter()
    with ThreadPoolExecutor(12) as pool, rows.open("x") as f:
        for i, r in enumerate(pool.map(audit, tasks(items, chains, order)), 1):
            counts[r["status"]] += 1
            print(json.dumps(r), file=f, flush=True)
            if i % 250 == 0:
                print(i, counts, flush=True)
            if counts["resource"] + counts["timeout"] >= 10:
                raise ValueError("worker")
    result = dict(pin, counts=counts, rows=sha(rows))
    write(root / "receipt.json", result)
    print(json.dumps(result, indent=2))


def reconcile():
    active()
    link, _, chains, order = population()
    pin = spec(link)
    a, pilot = verify("bound_pilot", pin, order[:64])
    b, rest = verify("bound_rest", pin, order[64:])
    by_stage = {k: Counter() for k in ["first", "later", "final", "branch"]}
    passed = Counter()
    all_events = Counter()
    displays = set()
    for r in pilot + rest:
        u, i, reason = r["parent"], r["index"], r["status"]
        steps = chains[u]["steps"]
        if (
            r["expected"] != digest(steps[i]["before"])
            or r["goals"] != len(steps[i]["incoming"])
            or (reason == "matched") != (r["expected"] == r["observed"])
            or (reason in {"matched", "different"}) != (r["observed"] is not None)
        ):
            raise ValueError("comparison")
        by_stage["first" if i == 0 else "later"][reason] += 1
        if i == len(steps) - 1:
            by_stage["final"][reason] += 1
        if r["goals"] > 1:
            by_stage["branch"][reason] += 1
        if reason == "matched":
            passed[u] += 1
            displays.add(r["observed"])
        all_events[u] += 1
    complete = [u for u, n in all_events.items() if passed[u] == n]
    result = dict(
        **pin,
        pilot=a,
        rest=b,
        by_stage=by_stage,
        parents=len(all_events),
        complete=len(complete),
        events=sum(all_events.values()),
        matched=sum(passed.values()),
        matched_distinct_displays=len(displays),
        complete_events=sum(passed[u] for u in complete)
    )
    write(OUT / "boundary_summary.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "report":
        reconcile()
    else:
        main(sys.argv[1])
