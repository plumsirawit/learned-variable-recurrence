"""Explain target hash differences without promoting any changed declaration."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

from . import qualified, project_check
from .cohort3 import documents, binding
from .corpus import sha
from .frontier import MANIFEST, inputs
from .night import OUT, active
from .release import stamp
from .release_audit import write
from .replay import LEAN, LIBS
from .typed_census import identities, read_pass


def compare(a, b):
    if a == b:
        return "same"
    if not isinstance(a, list) or not isinstance(b, list) or len(a) != len(b):
        return "other"
    if len(a) == 3 and a[0] == b[0] == "const":
        x, y = a[1], b[1]
        if (
            x
            and y
            and x[0] == y[0]
            and isinstance(y[1], str)
            and x[1] == y[1] + "_main"
            and a[2] == b[2]
        ):
            return "suffix"
        return "other"
    changes = {compare(x, y) for x, y in zip(a, b, strict=True) if x != y}
    return "suffix" if changes == {"suffix"} else "other"


def analyze(item):
    active()
    j, raw, path, ids, first, second = item
    requests = {first[u]["stop"]: ids[u]["name"] for u in ids}
    if len(requests) != len(ids):
        raise ValueError("binding")
    request = "\n".join(f"{k} {v}" for k, v in requests.items()) + "\0" + raw
    variants = []
    for worker, prefix, checks in [(qualified, "", first), (project_check, path + "\0", second)]:
        if sha(worker.BIN) != worker.BUILD:
            raise ValueError("probe")
        p = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=110", "--", str(worker.BIN)],
            input=prefix + request,
            capture_output=True,
            check=True,
            cwd=OUT,
            timeout=140,
            text=True,
            env=dict(
                LEAN_PATH=LIBS,
                LEAN_NUM_THREADS="1",
                LEAN_SYSROOT=str(LEAN.parent.parent),
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
        )
        if p.stderr or not p.stdout.endswith("D2_COMPLETE\n"):
            raise ValueError("probe failed")
        data = [
            json.loads(row[10:]) for row in p.stdout.split("\n") if row.startswith("D2_TARGET ")
        ]
        types = {r["stop"]: r["type"] for r in data}
        if (
            len(data) != len(ids)
            or types.keys() != requests.keys()
            or any(stamp(types[checks[u]["stop"]]) != checks[u]["target"] for u in ids)
        ):
            raise ValueError("stale evidence")
        variants.append(types)
    a, b = variants
    return {u: compare(a[r["stop"]], b[r["stop"]]) for u, r in ids.items()}


def main():
    active()
    ids = identities()
    first, a = read_pass("scope_a", ids)
    second, b = read_pass("project_all", ids)
    pins = inputs(MANIFEST)
    todo = []
    for j, raw, _ in documents({"dense", "sft"}):
        need = {
            u: r
            for u, r in ids[j].items()
            if u in a and u in b and a[u]["target"] != b[u]["target"]
        }
        if need:
            todo.append((j, raw, pins[j][0], need, a, b))
    if not 1 <= len(todo) <= 600:
        raise ValueError("scope")
    results = {}
    with ThreadPoolExecutor(5) as pool:
        for i, row in enumerate(pool.map(analyze, todo), 1):
            results.update(row)
            if i % 50 == 0:
                print(i, len(todo), Counter(results.values()), flush=True)
    obj = dict(
        **binding(),
        code=sha(Path(__file__)),
        default=first["receipt"],
        project=second["receipt"],
        modules=len(todo),
        classes=Counter(results.values()),
        uses=[],
        evidence=write(OUT / "drift.json", results),
    )
    write(OUT / "drift_receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main()
