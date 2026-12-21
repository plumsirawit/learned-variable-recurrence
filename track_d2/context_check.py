"""Audit portable human proofs with only the original imports. No student-facing context."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys

from . import qualified
from .corpus import sha
from .f2_scan import read, F
from .frontier import inputs, MANIFEST, digest
from .import_pairs import confirmed
from .night import OUT, active
from .policy_v4 import SOURCES, binding, reviewed
from .release import stamp
from .release_audit import write
from .replay import prefix, runtime, LEAN, run, accepted

TOOL = OUT / "header2/header"
SRC = "25a7391e35d38c1aa44a45eda291d336f1b36edeb2f70b843ac9efeac4e4d4fe"
BUILD = "146f87aeb9060099b8c0cff9ed6ddbc500c21fbeb67ad826e9acb61b0e6c03be"


def head(raw):
    active()
    if sha(TOOL) != BUILD or sha(Path(__file__).with_name("Header.lean")) != SRC:
        raise ValueError("parser")
    r = subprocess.run(
        [str(TOOL)],
        cwd=OUT,
        env=dict(LEAN_SYSROOT=str(LEAN.parent.parent), LEAN_NUM_THREADS="1"),
        input=raw,
        text=True,
        capture_output=True,
        timeout=25,
        check=True,
    )
    m = re.fullmatch(r"HEADER (\d+)\n", r.stdout)
    if r.stderr or not m:
        raise ValueError("header")
    n = int(m[1])
    if not 0 < n < len(raw.encode()):
        raise ValueError("bounds")
    return raw.encode()[:n].decode()


def check(src, name, uid):
    return qualified.inspect(src + "\n", {len(src.encode()): dict(name=name, id=uid)})


def controls():
    for a, b in [
        ("import Init", "open Nat"),
        (
            "/- α -/\nmodule\npublic import Init",
            "/-- documentation -/\ntheorem a : True := by trivial",
        ),
    ]:
        if head(a + "\n" + b + "\n") != a:
            raise ValueError("boundary")
    intro = "import Init\n"
    dep = "theorem earlier : True := by trivial\n"
    goal = "theorem fixed : True := earlier"
    st, prior = check(intro + dep + goal, "fixed", "a")
    st2, alone = check(intro + "theorem fixed : True := by trivial", "fixed", "a")
    failed, missing = check(intro + goal, "fixed", "a")
    if not (
        st == st2 == "ok"
        and len(prior) == len(alone) == 1
        and prior[0]["target"] == alone[0]["target"]
        and prior[0]["prior"] == [["earlier", None]]
        and failed == "error"
        and not missing
    ):
        raise ValueError("control")
    pre = "module\npublic import Init\n"
    decl = "theorem demo : True := by trivial"
    hidden = check(pre + decl, "demo", "b")
    visible = check(pre + "public section\n" + decl, "demo", "b")
    if hidden != ("ok", []) or visible[0] != "ok" or len(visible[1]) != 1:
        raise ValueError("visibility")
    return 7


def inventory(needed):
    reviewed(SOURCES, "supervision")
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    with (SOURCES / "direct.jsonl").open() as f:
        proofs = {u: x + y for k, u, x, y in map(json.loads, f) if k == "whole"}
    if len(proofs) != 7755:
        raise ValueError("unexpected cohort")
    wanted = {parents[u]["path"] for u in needed}
    pins = inputs(MANIFEST)
    tasks = {}
    for j, (path, oid, _) in enumerate(pins):
        if path not in wanted:
            continue
        active()
        doc = read(F / "input" / f"{j:04}.json", pins)
        imports = head(doc["raw"])
        for row in doc["decls"]:
            u = row["id"]
            if u not in needed:
                continue
            if (
                doc["group"] != "sft"
                or parents[u]["path"] != path
                or parents[u]["current_oid"] != oid
                or u in tasks
                or proofs[u] != row["head"] + row["body"]
                or digest(proofs[u]) != u
            ):
                raise ValueError("source drift")
            tasks[u] = (imports, {k: row[k] for k in ("name", "id", "head", "body")})
    if tasks.keys() != needed:
        raise ValueError("coverage")
    return tasks


def audit(item):
    (imports, row), reference = item
    u = row["id"]
    cmd, name = prefix([], dict(row, line=1), new=True, preserve=True)
    claim = cmd.removesuffix("\n#print axioms " + name + "\n")
    if cmd == claim:
        raise ValueError("frame")
    visibility = "public section\n" if re.search(r"^module\s*$", imports, re.M) else ""
    raw = imports + "\n\n" + visibility + claim
    status, found = check(raw, name, u)
    if status == "ok":
        if len(found) != 1:
            status = "unverified"
        elif found[0]["target"] != reference["target"]:
            status = "changed_target"
        elif found[0]["axioms"] != reference["axioms"]:
            status = "changed_axioms"
        elif found[0]["prior"] != reference["prior"]:
            status = "changed_references"
        else:
            status = "matched"
    cold = None
    if status.startswith("changed_") or status == "matched":
        cold, log = run(raw + "\n#print axioms " + name + "\n")
        if cold["status"] != "clean" or not accepted(log, name):
            status = "unclean"
    return dict(
        parent=u,
        cold=cold,
        public_scope=bool(visibility),
        imports=digest(imports),
        source=digest(raw + "\n"),
        status=status,
        local_reference=any(o is None for _, o in reference["prior"]),
        evidence=stamp(found),
    )


def main(label, workers):
    active()
    runtime()
    if label not in {"context2_pilot", "context2_rest"} or not 1 <= workers <= 12:
        raise ValueError("bounds")
    root = OUT / label
    root.mkdir(mode=0o700)
    tests = controls()
    reviewed(SOURCES, "supervision")
    typed, targets = confirmed()
    with (SOURCES / "direct.jsonl").open() as f:
        ordering = sorted(
            (u for k, u, x, y in map(json.loads, f) if k == "whole"),
            key=lambda u: stamp(["context", u]),
        )
    implementation = sha(Path(__file__))
    if label == "context2_pilot":
        order = ordering[:128]
    else:
        pilot = json.loads((OUT / "context2_pilot/receipt.json").read_bytes())
        if (
            pilot["code"] != implementation
            or pilot["order"] != stamp(ordering[:128])
            or pilot["tests"] != 7
            or pilot["counts"].get("matched", 0) == 0
            or pilot["rows"] != sha(OUT / "context2_pilot/rows.jsonl")
        ):
            raise ValueError("pilot")
        order = ordering[128:]
    tasks = inventory(set(order))
    spec = dict(
        **binding(),
        typed=typed,
        tests=tests,
        parser=BUILD,
        lean_source=SRC,
        checker=sha(Path(qualified.__file__)),
        probe=qualified.BUILD,
        code=implementation,
        order=stamp(order),
        uses=[],
        release_approved=False,
    )
    write(root / "spec.json", spec)
    rows = root / "rows.jsonl"
    counts = Counter()
    cross = Counter()
    with ThreadPoolExecutor(workers) as pool, rows.open("x") as f:
        for i, r in enumerate(pool.map(audit, [(tasks[u], targets[u]) for u in order]), 1):
            counts[r["status"]] += 1
            cross[("local_" if r["local_reference"] else "other_") + r["status"]] += 1
            print(json.dumps(r), file=f, flush=True)
            if i % 250 == 0:
                print(i, counts, flush=True)
            if counts["resource"] + counts["timeout"] >= 10:
                raise ValueError("worker")
    result = dict(spec, counts=counts, by_local=cross, requested=len(order), rows=sha(rows))
    write(root / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
