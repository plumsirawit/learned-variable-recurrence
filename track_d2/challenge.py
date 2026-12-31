"""Trusted training-only harness controls. Never read a held-out family."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import time

from .bpe import rows
from .frontier import W, check
from .replay import SAFE, accepted, prefix, run
from .views import docs


def trial(item):
    lines, r, action, preserve = item
    reports = []
    for new in (False, True):
        text, name = prefix(lines, r, action, new, preserve)
        record, log = run(text)
        ok = record["status"] == "clean" and accepted(log, name)
        reports.append(dict(record, ok=ok))
        if not ok and action:
            break
    return dict(uid=r["id"], action=action, reports=reports, ok=all(t["ok"] for t in reports))


def main(preserve):
    check()
    selected = sorted(uid for uid, k, *_ in rows("simple") if k == "whole")[:128]
    items = {}
    for _, d, lines in docs("sft"):
        for r in d["decls"]:
            if r["id"] in selected:
                items[r["id"]] = (lines, r)
    tasks = [(*items[k], None) for k in selected] + [
        (*items[k], act) for k in selected[:24] for act in SAFE[:4]
    ]
    tasks = [(*task, preserve) for task in tasks]
    dest = "suffix.jsonl" if preserve else "controls.jsonl"
    start = time.monotonic()
    counts = Counter()
    with (W / dest).open("x") as f, ThreadPoolExecutor(24) as pool:
        for result in pool.map(trial, tasks):
            print(json.dumps(result), file=f)
            counts.update(calls=len(result["reports"]))
            if result["action"]:
                counts.update(slots=1, original=int(result["reports"][0]["ok"]), both=int(result["ok"]))
            else:
                counts.update(trusted=1, passed=int(result["ok"]))
    print(json.dumps(dict(counts, seconds=time.monotonic() - start)))


if __name__ == "__main__":
    import sys

    main(sys.argv[1:] == ["suffix"])
