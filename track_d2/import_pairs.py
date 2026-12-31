"""Count only imported references backed by exact approved theorem matches at both ends."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from . import typed_census
from .build_edges import source
from .cohort3 import SOURCES, documents, binding
from .corpus import sha
from .frontier import inputs, MANIFEST, digest
from .night import active, OUT
from .release import stamp
from .release_audit import write
from .replay import LEAN, LIBS, ALLOWED

BIN = OUT / "edge_tool/edges"
BUILD = "f261966fd633e383c4e97cde5f9408b9fbf128200b5887f810e56535c701e8b2"
SRC = "d6c0e3e0c8e7639d1f13778ca602c19e63d0ca2273112962bcd5f2b338a20df2"


def confirmed():
    active()
    folder = OUT / "typed_a"
    receipt = folder / "receipt.json"
    pin = json.loads(receipt.read_bytes())
    if (
        sha(receipt) != sha(OUT / "typed_b/receipt.json")
        or pin["code"] != sha(Path(typed_census.__file__))
        or pin["evidence"] != sha(folder / "targets.json")
        or pin["uses"]
        or pin["release_approved"]
        or any(pin[k] != v for k, v in binding().items())
    ):
        raise ValueError("census")
    for label, info in pin["passes"].items():
        if info["receipt"] != sha(OUT / label / "receipt.json"):
            raise ValueError("parent")
    return sha(receipt), json.loads((folder / "targets.json").read_bytes())


def edge(uid, dep, targets, lookup):
    name, owner, kind, ty = dep
    key = lookup[(owner, name)]
    peer = targets[key]
    if (
        uid == key
        or kind not in {"signature", "theorem"}
        or peer["name"] != name
        or set(peer["axioms"]) - ALLOWED
        or set(targets[uid]["axioms"]) - ALLOWED
    ):
        raise ValueError("unbound")
    if peer["target"] != stamp(ty):
        return None
    return key


def inspect(profile, root, path, job, targets, lookup):
    active()
    j, raw, rows = job
    req = {targets[r["id"]]["stop"]: r for r in rows if r["id"] in targets}
    if not req:
        return dict(module=j, expected=0, status="empty", pairs=[])
    if "\0" in raw or sha(BIN) != BUILD:
        raise ValueError("tool")
    payload = "\0".join([profile, path, "\n".join(f"{k} {r['name']}" for k, r in req.items()), raw])
    failure = dict(module=j, expected=len(req), status="error", pairs=[])
    try:
        p = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=110", "--", str(BIN)],
            input=payload,
            cwd=root,
            timeout=140,
            capture_output=True,
            text=True,
            env=dict(
                LEAN_NUM_THREADS="1",
                LEAN_SYSROOT=str(LEAN.parent.parent),
                LEAN_PATH=LIBS,
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
        )
    except subprocess.TimeoutExpired:
        return dict(failure, status="timeout")
    if p.returncode or p.stderr or not p.stdout.endswith("D2_COMPLETE\n"):
        return failure
    pairs = []
    checked = set()
    mismatch = 0
    for line in p.stdout.split("\n"):
        if not line.startswith("D2_TARGET "):
            continue
        rec = json.loads(line[10:])
        u = req[rec["stop"]]["id"]
        if (
            u in checked
            or rec["name"] != targets[u]["name"]
            or stamp(rec["type"]) != targets[u]["target"]
            or sorted(rec["axioms"]) != targets[u]["axioms"]
        ):
            raise ValueError("target drift")
        checked.add(u)
        for dep in rec["prior"]:
            v = edge(u, dep, targets, lookup)
            if v is not None:
                pairs.append((u, v, dep[2]))
            else:
                mismatch += 1
    if len(checked) != len(req) or len(set(pairs)) != len(pairs):
        raise ValueError("coverage")
    return dict(module=j, expected=len(req), status="ok", pairs=sorted(pairs), mismatches=mismatch)


def main(label, workers):
    active()
    if label not in {"import_pilot", "import_path", "import_main"} or not 1 <= workers <= 6:
        raise ValueError("bounds")
    if digest(source()) != SRC or sha(BIN.with_name("Edges.lean")) != SRC:
        raise ValueError("source")
    root = OUT / label
    root.mkdir(mode=0o700)
    receipt, targets = confirmed()
    docs = sorted(documents({"dense", "sft"}), key=lambda d: stamp(d[0]))
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    modules = {u: p["path"].removesuffix(".lean").replace("/", ".") for u, p in parents.items()}
    lookup = {(modules[u], r["name"]): u for u, r in targets.items()}
    if len(lookup) != len(targets):
        raise ValueError("ambiguous qualified names")
    allow = root / "approved.txt"
    with allow.open("x") as f:
        for m, n in sorted(lookup):
            if any(c.isspace() for c in m + n):
                raise ValueError("ambiguous framing")
            print(m, n, file=f)
    profile = "main" if label == "import_main" else "path"
    if label == "import_pilot":
        docs = docs[:32]
    else:
        pilot = json.loads((OUT / "import_pilot/receipt.json").read_bytes())
        if (
            not pilot["parents"]
            or pilot["mismatches"]
            or pilot["code"] != sha(Path(__file__))
            or pilot["typed"] != receipt
            or pilot["approved"] != sha(allow)
        ):
            raise ValueError("pilot")
    pins = inputs(MANIFEST)
    spec = dict(
        **binding(),
        code=sha(Path(__file__)),
        probe=BUILD,
        lean_source=SRC,
        typed=receipt,
        approved=sha(allow),
        profile=profile,
        order=stamp([j for j, _, _ in docs]),
        uses=[],
        release_approved=False,
    )
    write(root / "spec.json", spec)

    def run(doc):
        return inspect(profile, root, pins[doc[0]][0], doc, targets, lookup)

    statuses = Counter()
    kinds = Counter()
    roots = set()
    errors = 0
    rows = root / "pairs.jsonl"
    with ThreadPoolExecutor(workers) as pool, rows.open("x") as f:
        for i, r in enumerate(pool.map(run, docs), 1):
            statuses[r["status"]] += 1
            errors += r.get("mismatches", 0)
            for u, v, k in r["pairs"]:
                if modules[u] == modules[v]:
                    raise ValueError("non-import")
                kinds[k] += 1
                roots.add(u)
            print(json.dumps(r), file=f, flush=True)
            if i % 200 == 0:
                print(i, statuses, kinds, errors, flush=True)
    if sha(allow) != spec["approved"]:
        raise ValueError("membership changed")
    obj = dict(
        spec, results=statuses, parents=len(roots), kinds=kinds, mismatches=errors, rows=sha(rows)
    )
    write(root / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
