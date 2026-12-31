"""How often do the inputs alone plus module imports reconstruct the initial display?"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
from . import initial, context_check
from .corpus import sha
from .frontier import digest
from .night import OUT, active
from .policy_v4 import binding
from .release import stamp
from .release_audit import write
from .replay import runtime


def controls():
    n = initial.controls()
    a = "import Init\nset_option autoImplicit false\n"
    b = "theorem t : a = a := "
    if initial.probe(a + "variable (a : Nat)\n" + b, "t") != (
        "ok",
        digest("a : Nat\n⊢ a = a"),
    ) or initial.probe(a + b, "t") != ("error", None):
        raise ValueError("variable")
    return n + 2


def audit(task):
    (header, row), item = task
    _, x, space, n, ref = item
    if row["head"] != x:
        raise ValueError("statement")
    visibility = "public section\n" if re.search(r"^module\s*$", header, re.M) else ""
    text = header + "\n\n" + visibility + x + space
    status, obs = initial.probe(text, row["name"])
    if status == "ok":
        status = "matched" if obs == ref else "different"
    return dict(
        parent=row["id"], steps=n, prefix=digest(text), expected=ref, observed=obs, status=status
    )


def spec(chain):
    if sha(Path(initial.__file__).with_name("Initial.lean")) != initial.SRC:
        raise ValueError("probe")
    return dict(
        **binding(),
        chain=chain,
        tests=8,
        probe=initial.BUILD,
        lean_source=initial.SRC,
        code=sha(Path(__file__)),
        initial=sha(Path(initial.__file__)),
        header=sha(Path(context_check.__file__)),
        uses=[],
        release_approved=False
    )


def main(label):
    active()
    runtime()
    if label not in {"detached_pilot", "detached_rest"} or controls() != 8:
        raise ValueError("scope")
    root = OUT / label
    root.mkdir(mode=0o700)
    link, items = initial.roster()
    pin = spec(link)
    ordering = sorted(items, key=lambda u: stamp(["initial", u]))
    if label == "detached_rest":
        pilot = OUT / "detached_pilot"
        r = json.loads((pilot / "receipt.json").read_bytes())
        if (
            any(r[k] != v for k, v in pin.items())
            or r["order"] != stamp(ordering[:64])
            or r["rows"] != sha(pilot / "rows.jsonl")
            or r["counts"].get("matched", 0) == 0
        ):
            raise ValueError("pilot")
        order = ordering[64:]
    else:
        order = ordering[:64]
    tasks = context_check.inventory(set(order))
    pin.update(order=stamp(order), requested=len(order), population=len(items))
    write(root / "spec.json", pin)
    rows = root / "rows.jsonl"
    counts = Counter()
    multi = Counter()
    with ThreadPoolExecutor(8) as pool, rows.open("x") as f:
        for i, r in enumerate(pool.map(audit, [(tasks[u], items[u]) for u in order]), 1):
            counts[r["status"]] += 1
            if r["steps"] > 1:
                multi[r["status"]] += 1
            print(json.dumps(r), file=f, flush=True)
            if i % 200 == 0:
                print(i, counts, flush=True)
            if counts["resource"] + counts["timeout"] >= 8:
                raise ValueError("worker")
    result = dict(pin, counts=counts, multi=multi, rows=sha(rows))
    write(root / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
