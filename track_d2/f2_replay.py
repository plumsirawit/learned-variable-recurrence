"""Cold module replays on the exact formal rendering, prior to supervision."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import re
import time

from .f2_scan import F, read, render
from .frontier import MANIFEST, inputs, digest, check
from .replay import run, instrument, fresh, accepted, runtime


def header(s):
    return (
        s.endswith(":=")
        and ":" in s[:-2]
        and not re.search(r"\b(let|have|where|do|match)\b", s)
        and all(s.count(a) == s.count(b) for a, b in ("()", "[]", "{}", "⟨⟩", "⦃⦄", "⟦⟧"))
    )


def prepared(doc, rec):
    alt, kept = render(doc)
    if rec["alt"] != digest(alt) or rec["oid"] != doc["oid"]:
        raise ValueError("F2 source drift")
    allowed = set(rec["allowed"])
    rows = []
    for r in doc["decls"]:
        if r["id"] not in allowed:
            continue
        t = kept[r["id"]][2]
        a, sep, b = t.partition(":=")
        if sep and b.strip() and header(a + sep):
            rows.append(dict(r, head=a + sep, body=b))
    return alt, rows


def certify(item):
    path, pins = item
    check()
    doc = read(path, pins)
    if doc["group"] != "sft":
        return Counter()
    recpath = F / "parsed" / path.name
    deadline = time.monotonic() + 900
    while not recpath.exists():
        check()
        if time.monotonic() > deadline:
            raise TimeoutError("pending parser")
        time.sleep(1)
    time.sleep(0.02)
    rec = json.loads(recpath.read_text())
    alt, rows = prepared(doc, rec)
    good = {r["id"] for r in rows}
    results = []
    if rows:
        for new in (False, True):
            info, log = run(instrument(alt.splitlines(True), rows, new))
            results.append(info)
            if info["status"] != "clean":
                good.clear()
                break
            good.intersection_update(
                r["id"] for r in rows if accepted(log, fresh(r) if new else r["name"])
            )
    with (F / "cert" / path.name).open("x") as f:
        json.dump(dict(oid=rec["oid"], checks=results, passed=sorted(good)), f)
    c = Counter(files=1, requested=len(rows), certified=len(good))
    c.update(r["status"] for r in results)
    return c


def main():
    check()
    runtime()
    (F / "cert").mkdir(mode=0o700)
    pins = inputs(MANIFEST)
    counts = Counter()
    start = time.monotonic()
    with ThreadPoolExecutor(18) as pool:
        paths = sorted((F / "input").glob("*.json"))
        for j, c in enumerate(pool.map(certify, ((p, pins) for p in paths))):
            counts.update(c)
            if j % 500 == 499:
                print(j + 1, counts, flush=True)
    print(json.dumps(dict(counts, seconds=time.monotonic() - start)))


if __name__ == "__main__":
    main()
