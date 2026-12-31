"""Independent namespace-exact check. Use only v3 inputs, never try to guess missing names."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from .build_scope import source
from .cohort3 import binding, documents
from .corpus import sha
from .frontier import digest
from .night import OUT, active
from .release import stamp
from .release_audit import write
from .replay import ALLOWED, LEAN, LIBS

BIN = OUT / "qualified/qualified"
BUILD = "5208623f99386c6fb6203adb7c8c2a74d8e768231449b73749277c07bb28af71"
SRC = "2b6d4b56a11046cb38e1d68e3498ea12d063ecb27afe5b84f132ec2793110198"


def inspect(raw, requests):
    active()
    if not requests or "\0" in raw or sha(BIN) != BUILD:
        raise ValueError("probe")
    q = "\n".join(str(end) + " " + r["name"] for end, r in requests.items())
    try:
        p = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=110", "--", str(BIN)],
            input=q + "\0" + raw,
            capture_output=True,
            text=True,
            timeout=140,
            cwd=OUT,
            env=dict(
                LEAN_SYSROOT=str(LEAN.parent.parent),
                LEAN_PATH=LIBS,
                LEAN_NUM_THREADS="1",
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
        )
    except subprocess.TimeoutExpired:
        return "timeout", []
    if p.returncode:
        return ("resource" if "failed to create thread" in p.stderr else "error"), []
    logs = p.stdout.split("\n")
    if p.stderr or logs[-2:] != ["D2_COMPLETE", ""]:
        return "unclean", []
    seen = set()
    found = []
    for line in logs[:-2]:
        if not line.startswith("D2_TARGET "):
            continue
        v = json.loads(line.removeprefix("D2_TARGET "))
        key = v["stop"]
        row = requests[key]
        if key in seen or not (row["name"] == v["name"] or v["name"].endswith("." + row["name"])):
            raise ValueError("binding")
        seen.add(key)
        if set(v["axioms"]) <= ALLOWED:
            found.append(
                dict(
                    parent=row["id"],
                    name=v["name"],
                    prior=v["prior"],
                    target=stamp(v["type"]),
                    axioms=sorted(v["axioms"]),
                    stop=key,
                )
            )
    return "ok", found


def controls():
    raw = "import Init\nnamespace B\ntheorem subject : True := by trivial"
    for name, expected in [("subject", ["B.subject"]), ("B.subject", []), ("other", [])]:
        st, rows = inspect(raw, {len(raw.encode()): dict(id="a", name=name)})
        if st != "ok" or [r["name"] for r in rows] != expected:
            raise ValueError("namespace")
    for mod in [raw.replace("by trivial", "by sorry"), raw.replace("True", "False")]:
        st, rows = inspect(mod, {len(mod.encode()): dict(id="a", name="subject")})
        if st not in {"ok", "error"} or rows:
            raise ValueError("invalid proof")
    return 5


def audit(job):
    i, raw, rs = job
    text = raw.encode()
    offsets = [0]
    for line in raw.splitlines(True):
        offsets.append(offsets[-1] + len(line.encode()))
    requests = {}
    for r in rs:
        span = r["head"] + r["body"]
        start = offsets[r["line"] - 1]
        stop = start + len(span.encode())
        if digest(span) != r["id"] or text[start:stop] != span.encode() or stop in requests:
            raise ValueError("span")
        requests[stop] = r
    status, found = inspect(raw, requests)
    return dict(module=i, requested=len(rs), status=status, found=found)


def main(label, workers):
    active()
    if digest(source()) != SRC or sha(BIN.with_name("Qualified.lean")) != SRC:
        raise ValueError("build")
    if label not in {"scope_pilot", "scope_a", "scope_b"} or not 1 <= workers <= 6:
        raise ValueError("bounds")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    tests = controls()
    jobs = sorted(documents({"dense", "sft"}), key=lambda d: stamp(d[0]))
    if label == "scope_pilot":
        jobs = [d for d in jobs if d[0] in {344, 348, 831, 1169}]
    else:
        pilot = json.loads((OUT / "scope_pilot/receipt.json").read_bytes())
        if (
            pilot["code"] != sha(Path(__file__))
            or pilot["checked"] != pilot["requested"]
            or pilot["checked"] < 250
        ):
            raise ValueError("pilot")
    pin = dict(
        **binding(),
        code=sha(Path(__file__)),
        probe=BUILD,
        lean_source=SRC,
        order=stamp([j for j, _, _ in jobs]),
        tests=tests,
        uses=[],
        release_approved=False
    )
    write(dest / "spec.json", pin)
    count = Counter()
    hits = 0
    requested = 0
    path = dest / "audit.jsonl"
    with ThreadPoolExecutor(workers) as pool, path.open("x") as out:
        for n, r in enumerate(pool.map(audit, jobs), 1):
            count[r["status"]] += 1
            hits += len(r["found"])
            requested += r["requested"]
            print(json.dumps(r), file=out, flush=True)
            if n % 200 == 0:
                print(n, count, hits, requested, flush=True)
    obj = dict(pin, results=count, requested=requested, checked=hits, rows=sha(path))
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
