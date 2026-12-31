"""Training control harness only. No generated Lean or external request interface."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

from .corpus import sha
from .frontier import digest
from .night import active, binding, OUT
from .prefix_audit import signature, inventory
from .release import stamp
from .release_audit import write
from .replay import LIBS, LEAN, SAFE, prefix, runtime

BWRAP = Path("/usr/bin/bwrap")
PIN = "e318903862396f96de3df57264e0158682b952fd3fb53ac23d876413e7b30f71"
TOOLCHAIN = LEAN.parent.parent


def command():
    active()
    runtime()
    if sha(BWRAP) != PIN:
        raise ValueError("isolation tool changed")
    args = [
        "/usr/bin/prlimit",
        "--cpu=45",
        "--as=34359738368",
        "--fsize=0",
        "--core=0",
        "--nofile=2048",
        "--",
        str(BWRAP),
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--cap-drop",
        "ALL",
        "--clearenv",
    ]
    for p in ["/lib", "/lib64", str(LEAN), *LIBS.split(":")]:
        if p.endswith("/packages/Cli/.lake/build/lib/lean") and not Path(p).exists():
            continue  # Absent in the pinned runtime. Preserve the missing search path.
        if not Path(p).exists() or not Path(p).is_absolute():
            raise ValueError("library root")
        args.extend(["--ro-bind", p, p])
    return args + [
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--perms",
        "0555",
        "--dir",
        "/private",
        "--chdir",
        "/private",
        "--remount-ro",
        "/",
        "--setenv",
        "LEAN_NUM_THREADS",
        "1",
        "--setenv",
        "LEAN_SYSROOT",
        str(TOOLCHAIN),
        "--setenv",
        "LEAN_PATH",
        LIBS,
        "--",
        str(LEAN),
        "-j1",
        "--stdin",
    ]


def _trusted(text, limit):
    args = command()
    start = time.monotonic()
    if limit <= 0:
        return "timeout", ""
    try:
        p = subprocess.run(
            args,
            input=text,
            text=True,
            capture_output=True,
            cwd=OUT,
            env={"PATH": "/usr/bin:/bin"},
            timeout=min(limit, 60),
            close_fds=True,
        )
    except subprocess.TimeoutExpired:
        return "timeout", ""
    if p.stderr.startswith("bwrap:") or "failed to create thread" in p.stderr:
        raise RuntimeError("worker unavailable: " + p.stderr[:140])
    if time.monotonic() - start > limit:
        return "timeout", ""
    if p.returncode or p.stderr or "sorry" in p.stdout or len(p.stdout) > 2**20:
        return "rejected", p.stdout + p.stderr
    return "clean", p.stdout


def proposal(x):
    if type(x) is not str or x not in SAFE:
        raise ValueError("closed grammar")
    return x


def controls():
    # Only hard-coded controls are interpreted. The caller cannot provide a file, import or script.
    sanity = """import Init
#eval show IO Unit from do
  for k in ["HOME", "SSH_AUTH_SOCK", "USER"] do
    if (← IO.getEnv k).isSome then throw (IO.userError "env")
  for p in ["/home", "/root", "/run", "/tmp/spongn/d2/green-2", "/tmp/spongn/d2/demo29"] do
    if (← System.FilePath.pathExists p) then throw (IO.userError "mount")
  if !(← System.FilePath.pathExists "/private") then throw (IO.userError "cwd")
  IO.println "ISOLATED"
"""
    result, log = _trusted(sanity, 20)
    if result != "clean" or log.strip() != "ISOLATED":
        raise ValueError(("mount or environment", result, log[:200]))
    fixed = "import Init\ntheorem d2 : 4+5=9 := by rfl\n#print axioms d2\n#check d2\n"
    result, log = _trusted(fixed, 20)
    if result != "clean" or signature(log, "d2")[0] != "pass":
        raise ValueError("invalid positive")
    for script in [
        fixed.replace("=9", "=10"),
        fixed.replace("rfl", "sorry"),
        fixed.replace("import Init", "import Init\naxiom alien : 4+5=9").replace(
            "rfl", "exact alien"
        ),
    ]:
        res, log = _trusted(script, 20)
        if res == "timeout" or (res == "clean" and signature(log, "d2")[0] == "pass"):
            raise ValueError("false positive")
    bad = ["rfl\n", "rfl\n#check True", "rfl --", "sorry", "unsafe", "", None, "grind\x00"]
    for token in bad:
        try:
            proposal(token)
        except ValueError:
            continue
        raise ValueError("action escaped")
    return dict(positive=1, negative=3, grammar_rejections=len(bad), isolation=1, tool=PIN)


def paired(item, action, deadline, expected=None):
    lines, row = item
    if action is not None:
        proposal(action)
    logs = []
    first = None
    for new in (False, True):
        text, name = prefix(lines, row, action, new, preserve=True)
        text += "#check " + name + "\n"
        status, log = _trusted(text, deadline - time.monotonic())
        desc = None
        if status == "clean":
            status, desc = signature(log, name)
        if status == "pass" and expected is not None and desc["target"] != expected:
            status = "wrong_target"
        if status == "pass" and new and desc != first:
            status = "pair_mismatch"
        if time.monotonic() > deadline:
            status = "timeout"
        logs.append(dict(status=status, source=digest(text), log=digest(log), signature=desc))
        if status != "pass":
            break
        first = desc
    return dict(action=action, status=status, checks=logs)


def fixture(item):
    active()
    reference = paired(item, None, time.monotonic() + 90)
    visits = []
    start = time.monotonic()
    if reference["status"] == "pass":
        target = reference["checks"][0]["signature"]["target"]
        for a in SAFE:
            if time.monotonic() >= start + 90:
                break
            r = paired(item, a, start + 90, target)
            visits.append(r)
            if r["status"] in ("pass", "timeout"):
                break
    return dict(
        parent=item[1]["id"], reference=reference, attempts=visits, wall=time.monotonic() - start
    )


def execute(label, start, end, workers):
    if (
        label not in {"iso_pilot", "iso_rest"}
        or (start, end) != ({"iso_pilot": (0, 16), "iso_rest": (16, 512)}[label])
        or not 1 <= workers <= 6
    ):
        raise ValueError("scope")
    active()
    dest = OUT / label
    dest.mkdir(mode=0o700)
    facts = controls()
    cases = inventory()[start:end]
    spec = dict(
        **binding(),
        checker=sha(Path(__file__)),
        command=stamp(command()),
        tests=facts,
        order=stamp([r["id"] for _, r in cases]),
        start=start,
        end=end,
        actions=SAFE,
        role="trusted_training_control",
        uses=[],
        release_approved=False
    )
    write(dest / "spec.json", spec)
    count = Counter()
    outcomes = Counter()
    wins = Counter()
    wall = 0.0
    path = dest / "rows.jsonl"
    with ThreadPoolExecutor(workers) as pool, path.open("x") as out:
        for n, row in enumerate(pool.map(fixture, cases), 1):
            print(json.dumps(row), file=out, flush=True)
            ref = row["reference"]
            count.update(
                parents=1,
                reference_calls=len(ref["checks"]),
                reference_pass=int(ref["status"] == "pass"),
            )
            for visit in row["attempts"]:
                count.update(proposals=1, proposal_calls=len(visit["checks"]))
                outcomes[visit["status"]] += 1
                if visit["status"] == "pass":
                    wins[visit["action"]] += 1
            wall += row["wall"]
            if n % 64 == 0:
                print(n, count, flush=True)
    obj = dict(
        spec,
        counts=count,
        outcomes=outcomes,
        first_closure=wins,
        search_seconds=wall,
        rows=sha(path),
    )
    write(dest / "receipt.json", obj)
    print(json.dumps(obj), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["controls"]:
        print(json.dumps(controls()))
    else:
        execute(sys.argv[1], *map(int, sys.argv[2:]))
