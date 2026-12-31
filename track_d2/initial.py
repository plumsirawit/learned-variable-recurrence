"""Answer-blind initial display check in the pinned verifier. No student use."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from .corpus import sha
from .f2_data import goal
from .f2_scan import F, read
from .frontier import MANIFEST, digest, inputs
from .night import active, OUT
from .policy_v4 import binding, reviewed, SOURCES
from .projection import traces, actions
from .release import stamp
from .release_audit import write
from .replay import LEAN, LIBS, runtime

BIN = OUT / "initial2/initial"
BUILD = "4e38d35f27b57a2b1042c96d085a3e23b0409301c88d17f66ce656ef7e05deb7"
SRC = "17b8d9a2cac349b16dd92b115f14d243039ad8517b54000e346ebf3a804ee703"


def probe(text, name):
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
        json.loads(l.removeprefix("D2_INITIAL ")) for l in lines[:-2] if l.startswith("D2_INITIAL ")
    ]
    if len(events) != 1:
        return "missing_or_ambiguous", None
    ev = events[0]
    if ev["name"] != name and not ev["name"].endswith("." + name):
        return "name", None
    display = ev["before"].strip()
    if ev["goals"] != 1 or not goal(display):
        return "filter", None
    return "ok", digest(display)


def controls():
    a = "import Init\nnamespace B\nvariable (a : Nat)\n"
    b = "theorem t : a = a := "
    ok = ("ok", digest("a : Nat\n⊢ a = a"))
    if not (
        probe(a + b, "t") == ok
        and probe(a + b, "B.t") == ok
        and probe(a + b, "other") == ("name", None)
        and probe(a + "theorem t : False := ", "t") == ("ok", digest("⊢ False"))
        and probe(a + "#check missingXX\n" + b, "t") == ("error", None)
        and probe(a + "theorem t : missingXX := ", "t") == ("error", None)
    ):
        raise ValueError("control")
    return 6


def roster():
    reviewed(SOURCES, "supervision")
    link, chains = traces()
    items = {}
    with (SOURCES / "direct.jsonl").open() as f:
        for k, u, x, y in map(json.loads, f):
            if k == "whole" and u in chains:
                chain = chains[u]
                acts = actions(x, y, chain)
                if u in items or len(chain["steps"][0]["incoming"]) != 1:
                    raise ValueError("chain")
                items[u] = (
                    chain["offset"],
                    x,
                    y[: len(y) - len(y.lstrip())],
                    len(acts),
                    digest(chain["steps"][0]["before"]),
                )
    return link, items


def prepare(items, order):
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    wanted = {parents[u]["path"] for u in order}
    take = set(order)
    pins = inputs(MANIFEST)
    tasks = {}
    for j, (path, oid, _) in enumerate(pins):
        if path not in wanted:
            continue
        active()
        doc = read(F / "input" / f"{j:04}.json", pins)
        raw = doc["raw"].encode()
        for row in doc["decls"]:
            u = row["id"]
            if u not in take:
                continue
            off, x, space, n, ref = items[u]
            text = (x + row["body"]).encode()
            if (
                doc["group"] != "sft"
                or parents[u]["path"] != path
                or parents[u]["current_oid"] != oid
                or u in tasks
                or x != row["head"]
                or digest(text.decode()) != u
                or not row["body"].startswith(space + "by")
                or off < 0
                or raw[off : off + len(text)] != text
            ):
                raise ValueError("parent")
            tasks[u] = (u, row["name"], raw, off + len((x + space).encode()), n, ref)
    if tasks.keys() != take:
        raise ValueError("source")
    return [tasks[u] for u in order]


def audit(task):
    u, name, raw, end, n, ref = task
    pre = raw[:end].decode()
    state, observed = probe(pre, name)
    if state == "ok":
        state = "matched" if observed == ref else "different"
    return dict(
        parent=u, steps=n, prefix=digest(pre), expected=ref, observed=observed, status=state
    )


def main(label, workers):
    active()
    runtime()
    if (
        label not in {"initial_pilot", "initial_rest"}
        or not 1 <= workers <= 8
        or sha(Path(__file__).with_name("Initial.lean")) != SRC
    ):
        raise ValueError("scope")
    root = OUT / label
    root.mkdir(mode=0o700)
    tests = controls()
    link, items = roster()
    spec = dict(
        **binding(),
        chain=link,
        tests=tests,
        probe=BUILD,
        lean_source=SRC,
        code=sha(Path(__file__)),
        uses=[],
        release_approved=False,
    )
    ordering = sorted(items, key=lambda u: stamp(["initial", u]))
    if label == "initial_rest":
        pilot = OUT / "initial_pilot"
        r = json.loads((pilot / "receipt.json").read_bytes())
        if (
            any(r[k] != v for k, v in spec.items())
            or r["order"] != stamp(ordering[:64])
            or r["rows"] != sha(pilot / "rows.jsonl")
            or r["counts"].get("matched", 0) == 0
        ):
            raise ValueError("pilot")
        order = ordering[64:]
    else:
        order = ordering[:64]
    tasks = prepare(items, order)
    spec.update(order=stamp(order), requested=len(order), population=len(items))
    write(root / "spec.json", spec)
    rows = root / "rows.jsonl"
    counts = Counter()
    multi = Counter()
    with ThreadPoolExecutor(workers) as pool, rows.open("x") as f:
        for i, r in enumerate(pool.map(audit, tasks), 1):
            counts[r["status"]] += 1
            if r["steps"] > 1:
                multi[r["status"]] += 1
            print(json.dumps(r), file=f, flush=True)
            if i % 200 == 0:
                print(i, counts, flush=True)
            if counts["resource"] + counts["timeout"] >= 8:
                raise ValueError("worker")
    result = dict(spec, counts=counts, multi=multi, rows=sha(rows))
    write(root / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
