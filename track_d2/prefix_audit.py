"""Training-only cold proof rechecks, with independent names and source-bound receipts."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
import time

from .corpus import sha
from .frontier import digest
from .night import approved, binding, active, OUT
from .release import stamp
from .release_audit import write
from .replay import prefix, run, AX, ALLOWED


def signature(log, name):
    # Anchor the final two inspection commands. Ignore earlier diagnostics in trusted prefixes.
    hits = list(AX.finditer(log))
    if not hits:
        return "missing_axioms", None
    hit = hits[-1]
    full, axioms = hit.groups()
    if full != name and not full.endswith("." + name):
        return "wrong_name", None
    ax = sorted(a.strip() for a in (axioms or "").split(",") if a.strip())
    if not set(ax) <= ALLOWED:
        return "blocked_axiom", None
    target = log[hit.end() :].strip()
    for key in (full, name):
        if target.startswith((key + " ", key + "\n", key + ".{")):
            tail = target[len(key) :]
            if ":" in tail and not re.search(r"\b(error|warning|sorry)\b", tail):
                return "pass", dict(axioms=ax, target=digest(" ".join(tail.split())))
    return "missing_type", None


def check_row(item):
    active()
    lines, row = item
    checks = []
    for fresh in (False, True):
        active()
        text, name = prefix(lines, row, new=fresh, preserve=True)
        info, log = run(text + "#check " + name + "\n")
        status = info["status"]
        sig = None
        if status == "clean":
            status, sig = signature(log, name)
        checks.append(dict(info, decision=status, signature=sig))
        if status != "pass":
            break
    if status == "pass" and checks[0]["signature"] != checks[1]["signature"]:
        status = "inspection_mismatch"
    return dict(parent=row["id"], outcome=status, checks=checks)


def inventory():
    jobs = {}
    for _, text, rows in approved({"sft"}):
        lines = text.splitlines(True)
        for r in rows:
            jobs[r["id"]] = (lines, r)
    if len(jobs) != 14791:
        raise ValueError("inventory")
    return [jobs[u] for u in sorted(jobs)]


def audit(label, start, end, workers):
    active()
    if not re.fullmatch("[a-z0-9_]+", label) or not (
        0 <= start < end <= 14791 and 1 <= workers <= 14
    ):
        raise ValueError("bounds")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    jobs = inventory()[start:end]
    pin = dict(
        **binding(),
        checker=sha(Path(__file__)),
        start=start,
        end=end,
        order=stamp([r["id"] for lines, r in jobs]),
        uses=[],
        release_approved=False
    )
    write(dest / "spec.json", pin)
    counts = Counter()
    out = dest / "rows.jsonl"
    begin = time.monotonic()
    calls = 0
    with out.open("x") as f, ThreadPoolExecutor(workers) as pool:
        for i, r in enumerate(pool.map(check_row, jobs), 1):
            print(json.dumps(r, sort_keys=True), file=f, flush=True)
            counts[r["outcome"]] += 1
            calls += len(r["checks"])
            if i % 250 == 0:
                print(i, counts, round(time.monotonic() - begin), flush=True)
    obj = dict(pin, outcomes=counts, calls=calls, rows=sha(out))
    write(dest / "receipt.json", obj)
    print(json.dumps(obj), flush=True)


if __name__ == "__main__":
    audit(sys.argv[1], *map(int, sys.argv[2:]))
