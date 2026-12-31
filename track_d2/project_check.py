"""Reference check with canonical module identity and the project's non-linter options."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from .build_project import project
from .cohort3 import documents, binding
from .corpus import sha
from .frontier import inputs, MANIFEST, digest, W
from .night import OUT, active
from .option_probe import FLAGS
from .release import stamp
from .release_audit import write
from .replay import ALLOWED, LEAN, LIBS

BIN = OUT / "project2/project"
BUILD = "6fac17343070b7f890e6aacf7efc6c2243484e7a7241554f505d167089596103"
SRC = "9ed158db731fd6c3aa2e0f4e3b961958aa75408073bf6c1194b3a46e3ef020d6"
PROJECT = "6d5702fcc7a9677f3cb06c0121f573795c9679b567cf1d589a82c45affb1aa1c"


def audit(job):
    active()
    path, (i, raw, rs) = job
    result = dict(module=i, requested=len(rs), status="error", found=[])
    data = raw.encode()
    if (
        not path.startswith("Mathlib/")
        or not path.endswith(".lean")
        or "\0" in raw
        or (W / "runtime" / path).read_bytes() != data
        or sha(BIN) != BUILD
    ):
        raise ValueError("drift")
    offsets = [0]
    for line in raw.splitlines(True):
        offsets.append(offsets[-1] + len(line.encode()))
    req = {}
    for row in rs:
        start = offsets[row["line"] - 1]
        span = row["head"] + row["body"]
        stop = start + len(span.encode())
        if data[start:stop] != span.encode() or digest(span) != row["id"] or stop in req:
            raise ValueError("span")
        req[stop] = row
    wire = path + "\0" + "\n".join(f"{k} {r['name']}" for k, r in req.items()) + "\0" + raw
    try:
        p = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=110", "--", str(BIN)],
            input=wire,
            text=True,
            capture_output=True,
            timeout=140,
            cwd=OUT,
            env=dict(
                LEAN_PATH=LIBS,
                LEAN_NUM_THREADS="1",
                LEAN_SYSROOT=str(LEAN.parent.parent),
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
        )
    except subprocess.TimeoutExpired:
        return dict(result, status="timeout")
    if p.returncode or p.stderr or not p.stdout.endswith("D2_COMPLETE\n"):
        return result
    found = []
    for line in p.stdout.split("\n"):
        if not line.startswith("D2_TARGET "):
            continue
        v = json.loads(line[10:])
        r = req.pop(v["stop"])
        if not ("." + v["name"]).endswith("." + r["name"]):
            raise ValueError("binding")
        if set(v["axioms"]) <= ALLOWED:
            found.append(
                dict(
                    parent=r["id"],
                    name=v["name"],
                    target=stamp(v["type"]),
                    stop=v["stop"],
                    prior=v["prior"],
                    axioms=sorted(v["axioms"]),
                )
            )
    return dict(result, status="ok", found=found)


def main(label, workers):
    active()
    if label not in {"project_pilot", "project_all"} or not 1 <= workers <= 6:
        raise ValueError("bounds")
    if (
        digest(project()) != SRC
        or sha(BIN.with_name("Project.lean")) != SRC
        or sha(W / "runtime/lakefile.lean") != PROJECT
    ):
        raise ValueError("tool")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    jobs = sorted(documents({"sft", "dense"}), key=lambda d: stamp(d[0]))
    if label == "project_pilot":
        jobs = [
            d for d in jobs if d[0] in {3425, 2465, 2112, 2109, 1393, 2505, 344, 348, 831, 1169}
        ]
    else:
        prev = json.loads((OUT / "project_pilot/receipt.json").read_bytes())
        if (
            prev["code"] != sha(Path(__file__))
            or prev["checked"] != 403
            or prev["results"] != {"ok": 10}
        ):
            raise ValueError("pilot")
    pins = inputs(MANIFEST)
    spec = dict(
        **binding(),
        code=sha(Path(__file__)),
        probe=BUILD,
        lean_source=SRC,
        order=stamp([d[0] for d in jobs]),
        project=PROJECT,
        flags=FLAGS,
        uses=[],
        release_approved=False,
    )
    write(dest / "spec.json", spec)
    path = dest / "audit.jsonl"
    requested = checked = 0
    statuses = Counter()
    with ThreadPoolExecutor(workers) as pool, path.open("x") as out:
        for j, r in enumerate(pool.map(audit, [(pins[d[0]][0], d) for d in jobs]), 1):
            requested += r["requested"]
            checked += len(r["found"])
            statuses[r["status"]] += 1
            print(json.dumps(r), file=out, flush=True)
            if j % 200 == 0:
                print(j, statuses, checked, requested, flush=True)
    obj = dict(spec, requested=requested, checked=checked, results=statuses, rows=sha(path))
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
