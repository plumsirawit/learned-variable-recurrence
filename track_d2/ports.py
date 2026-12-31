"""Restricted, separately identified scalar ports. Never execute an upstream file."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import time

from .canonical import H, restricted
from .bpe import E, tokenizer
from .corpus import sha
from .replay import run, accepted, runtime
from .frontier import check


def port(item):
    src, (prior, uid, goal, body) = item
    if not restricted(goal, body):
        raise ValueError("outside scalar grammar")
    rec = dict(source=src, prior=prior, uid=uid, checks=[])
    for i, name in enumerate(("dTwoPort", "dTwoFresh")):
        prefix = "import Mathlib\ntheorem " + name + " " + goal + " := "
        report, log = run(prefix + body + "\n#print axioms " + name + "\n")
        rec["checks"].append(report)
        if report["status"] != "clean" or not accepted(log, name):
            rec["status"] = "inconclusive" if report["status"] == "timeout" else "proof_failed"
            if i:
                rec["status"] = "repeat_failed"
            elif report["status"] == "error":
                # Diagnostic only. This result can never earn proof credit.
                diag, _ = run(prefix + "by sorry\n")
                rec["checks"].append(diag)
                if diag["status"] != "admission":
                    rec["status"] = "statement_failed" if diag["status"] == "error" else "inconclusive"
            return rec
    rec["status"] = "twice"
    return rec


def main():
    check()
    runtime()
    tok = tokenizer()
    items = []
    for r in map(json.loads, (E / "canonical.jsonl").read_text().splitlines()):
        path = H / (r["file"] + ".scalar2")
        if sha(path) != r["scalar"]:
            raise ValueError("port input drift")
        items.extend((r["file"], row) for row in map(json.loads, path.read_text().splitlines()))
    if len(items) > 128:
        raise ValueError("budget")
    counts = defaultdict(Counter)
    start = time.monotonic()
    with ThreadPoolExecutor(12) as pool, (H / "ports.jsonl").open("x") as f:
        for item, r in zip(items, pool.map(port, items), strict=True):
            print(json.dumps(r), file=f, flush=True)
            c = counts[r["source"] + "/" + r["prior"]]
            c.update(count=1, calls=len(r["checks"]))
            c[r["status"]] += 1
            if r["status"] == "twice":
                c.update(response_bpe=len(tok.encode(item[1][-1]).ids))
    print(json.dumps(dict(seconds=time.monotonic() - start, counts=counts)))


if __name__ == "__main__":
    main()
