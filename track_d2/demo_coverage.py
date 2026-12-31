"""Postflight exposure on affirmative training identities only. No holdout matching."""

from collections import Counter
import json
from statistics import median

from .corpus import sha
from .demo import BASE, GREEN, ROOT, STORE, LAST, plan, cursor, review_alarm
from .f2_data import evidence, F, REPORT


def coverage():
    graph, manifest, schedule = plan()
    result = json.loads((REPORT.parent / "demo/result.json").read_bytes())
    end = result["images"][-1]
    if (
        end["step"] != LAST
        or end["cursor"] != cursor(LAST, schedule)
        or result["spec"]["tokenizer"] != graph["tokenizer"]
        or graph["lineage"][graph["tokenizer"]]["sha256"] != manifest["tokenizer"]
    ):
        raise ValueError("trajectory drift")
    history = F / "formal/parents.jsonl"
    register = BASE / "attribution.json"
    if (
        sha(history) != evidence("records")["parents"]
        or sha(register) != evidence("rights")["register"]
    ):
        raise ValueError("scope drift")
    files = json.loads(register.read_bytes())
    approved = json.loads((BASE / "direct-parents.json").read_bytes())
    held = Counter()
    with history.open() as rows:
        for u, role, path, oid, family in map(json.loads, rows):
            file = files[path]
            if file["oid"] != oid:
                raise ValueError("blob mismatch")
            if u in approved:
                if file["decision"] != "GREEN" or approved.pop(u) != dict(
                    source=u, role=role, path=path, oid=oid, family=family
                ):
                    raise ValueError("unexpected parent")
            else:
                if file["decision"] != "YELLOW":
                    raise ValueError("reassess uncovered parent")
                held[role + "_" + file["reason"]] += 1
    if approved:
        raise ValueError("missing historical parent")

    # Input/label union spans zero through the final target inclusive.
    stop = end["cursor"]["dense"] + 1
    fit = set(json.loads((GREEN / "fit.json").read_bytes()))
    dense = Counter()
    with (STORE / "dense.idx").open() as rows:
        for line in rows:
            _, kind, uid, first, width = line.split()
            offset, size = int(first), int(width)
            used = max(0, min(size, stop - offset))
            bucket = "full" if used == size else "partial" if used else "unused"
            dense[kind + "_" + bucket] += 1
            dense["content_seen"] += min(used, size - 1)
            dense["eos_seen"] += used == size
            if not used:
                dense["unused_in_fit" if uid in fit else "unused_outside_fit"] += 1
    if dense["content_seen"] + dense["eos_seen"] != stop:
        raise ValueError("coverage mismatch")
    norms = []
    for name, key in [("demo29", "raw_log_sha256"), ("demo29_reviewed", "continuation_log")]:
        log = ROOT / (name + ".log")
        if sha(log) != result[key]:
            raise ValueError("changed log")
        for line in log.read_text().splitlines():
            if line.startswith("{"):
                event = json.loads(line)
                if event.get("phase") in ("cut", "restart", "final", "completed"):
                    norms.append(event["norm"])
    if len(norms) != LAST or any(review_alarm(norms[:i], i) for i in range(155, LAST + 1)):
        raise ValueError("unexpected continuation")
    return dict(
        held_parents=held,
        dense=dense,
        tokenizer_node=graph["tokenizer"],
        tokenizer_sha256=manifest["tokenizer"],
        continuation_peak=max(norms[154:]),
        continuation_peak_rolling_median=max(
            median(norms[i - 20 : i]) for i in range(155, LAST + 1)
        ),
    )


if __name__ == "__main__":
    print(json.dumps(coverage(), indent=2))
