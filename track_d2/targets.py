"""Training-only structural type audit and prior-premise census. No rendered term supply."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
import sys
from pathlib import Path

from .cohort3 import documents, binding
from .corpus import sha
from .night import OUT, active
from .release import stamp
from .release_audit import write
from .replay import LEAN, LIBS, ALLOWED

BINARY = OUT / "targets2"
BUILD = "ae12f8d08c4eeef7b302e5d697bd2b6919073bffb9408b87bc7f800859e30b83"
SRC = "e5592d632718797527c857ccd94082d6c2b85200538f506c74c33672f2ddb927"


def inspect(raw, requests):
    active()
    if sha(BINARY) != BUILD or sha(Path(__file__).with_name("Targets.lean")) != SRC:
        raise ValueError("probe changed")
    request = "\n".join(f"{k} {r['name']}" for k, r in requests.items())
    if "\x00" in raw or not request:
        raise ValueError("invalid request")
    try:
        p = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=110", "--", str(BINARY)],
            input=request + "\0" + raw,
            env=dict(
                LEAN_SYSROOT=str(LEAN.parent.parent),
                LEAN_PATH=LIBS,
                LEAN_NUM_THREADS="1",
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
            cwd=OUT,
            capture_output=True,
            text=True,
            timeout=140,
        )
    except subprocess.TimeoutExpired:
        return "timeout", []
    if p.returncode:
        return ("resource" if "failed to create thread" in p.stderr else "error"), []
    lines = p.stdout.split("\n")
    if lines[-2:] != ["D2_COMPLETE", ""] or p.stderr:
        return "unclean", []
    found = {}
    for line in lines:
        if not line.startswith("D2_TARGET "):
            continue
        ev = json.loads(line[10:])
        key = ev["stop"]
        row = requests[key]
        uid = row["id"]
        if uid in found or not (
            ev["name"] == row["name"] or ev["name"].endswith("." + row["name"])
        ):
            raise ValueError("binding")
        if not set(ev["axioms"]) <= ALLOWED:
            continue
        found[uid] = dict(
            parent=uid,
            name=ev["name"],
            target=stamp(ev["type"]),
            axioms=sorted(ev["axioms"]),
            prior=ev["prior"],
            stop=key,
        )
    return "ok", list(found.values())


def audit(doc):
    i, raw, rows = doc
    offsets = [0]
    for line in raw.splitlines(True):
        offsets.append(offsets[-1] + len(line.encode()))
    requests = {offsets[r["line"] - 1] + len((r["head"] + r["body"]).encode()): r for r in rows}
    if len(requests) != len(rows):
        raise ValueError("span collision")
    status, found = inspect(raw, requests)
    return dict(module=i, requested=len(rows), status=status, found=found)


def test():
    def parse(t):
        dest = "import Init\n" + t
        n = "subject"
        return inspect(dest, {len(dest.encode()): dict(name=n, id="test")})

    def ok(t):
        status, res = parse(t)
        if status != "ok" or len(res) != 1:
            raise ValueError("positive")
        return res[0]

    a = ok("theorem subject (x : Nat) : x=x := rfl")
    b = ok("theorem subject (y : Nat) : y=y := by rfl")
    c = ok("theorem subject (x : Nat) : x+1=x+1 := rfl")
    d = ok("theorem prior (x : Nat) : x=x := rfl\ntheorem subject (x : Nat) : x=x := prior x")
    if not (
        a["target"] == b["target"] == d["target"] != c["target"] and d["prior"] == [["prior", None]]
    ):
        raise ValueError("structural drift")
    for s in [
        "theorem subject : False := by sorry",
        "axiom alien : False\ntheorem subject : False := alien",
        "theorem subject : False := by trivial",
        "theorem another : True := by trivial",
        "theorem invalid : False := by trivial\ntheorem subject : True := by trivial",
    ]:
        outcome, res = parse(s)
        if outcome not in ("ok", "error") or res:
            raise ValueError("failed control")
    return dict(positive=4, negative=5)


def main(label, workers):
    active()
    if not 1 <= workers <= 10 or not re.fullmatch("target_(pilot|full|repeat)", label):
        raise ValueError("bounds")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    tests = test()
    jobs = sorted(documents({"dense", "sft"}), key=lambda d: stamp(d[0]))
    if label == "target_pilot":
        jobs = jobs[:16]
    else:
        pilot = json.loads((OUT / "target_pilot/receipt.json").read_bytes())
        if (
            pilot["checked"] != pilot["requested"]
            or pilot["source"] != binding()["source"]
            or pilot["code"] != sha(Path(__file__))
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
        release_approved=False,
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
    print(json.dumps(obj))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
