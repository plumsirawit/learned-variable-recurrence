"""Small trusted AST mutation controls and independent cold prefix challenges."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json

from .frontier import MANIFEST, inputs, check
from .f2_scan import F, read, clean, parse
from .f2_replay import prepared
from .replay import runtime, prefix, run, accepted, SAFE


def controls():
    source = "import Init\n/-- doc -/\ntheorem «formal» (n : Nat) : n/- outer /- inner -/ -/= n := by\n  -- note\n  rfl\n"
    # Keep the prefix documentation parser-private. The student slice starts at theorem.
    h = source.index("theorem")
    alt = source[:h] + clean(source[h:])
    marker = alt.replace("= n :=", "= 0 :=")
    if parse(source, alt)[0] != "ok" or parse(source, marker)[0] == "ok":
        raise ValueError("parse gate")
    for proof in ["sorry", "exact invalidProp", "exact False.elim True.intro"]:
        info, log = run(
            "import Init\ntheorem invalidProp : False := by " + proof + "\n#print axioms invalidProp\n"
        )
        if info["status"] == "clean" and accepted(log, "invalidProp"):
            raise ValueError("false credit")


def attempt(task):
    lines, row, act = task
    results = []
    for new in (False, True):
        text, name = prefix(lines, row, act, new, True)
        receipt, log = run(text)
        ok = receipt["status"] == "clean" and accepted(log, name)
        results.append(dict(receipt, accepted=ok))
        if not ok:
            break
    return dict(uid=row["id"], action=act, checks=results, accepted=ok)


def main():
    check()
    runtime()
    controls()
    pins = inputs(MANIFEST)
    selected = {}
    for p in sorted((F / "cert").glob("*.json")):
        doc = read(F / "input" / p.name, pins)
        allowed = set(json.loads(p.read_text())["passed"])
        if allowed:
            alt, rs = prepared(doc, json.loads((F / "parsed" / p.name).read_text()))
            lines = alt.splitlines(True)
            for r in rs:
                if r["id"] in allowed:
                    selected[r["id"]] = (lines, r)
    keys = sorted(selected)[:64]
    if len(keys) != 64:
        raise ValueError("incomplete cohort")
    jobs = [(*selected[k], act) for k in keys for act in (None, *SAFE[:4])]
    c = Counter()
    wins = set()
    with ThreadPoolExecutor(18) as pool, (F / "controls.jsonl").open("x") as out:
        for r in pool.map(attempt, jobs):
            print(json.dumps(r), file=out)
            c["calls"] += len(r["checks"])
            if r["action"]:
                c["slots"] += 1
                if r["accepted"]:
                    wins.add(r["uid"])
            else:
                c["trusted"] += 1
                c["paired"] += int(r["accepted"])
    print(json.dumps(dict(c, roots_with_symbolic_closure=len(wins), negative_controls=4)))


if __name__ == "__main__":
    main()
