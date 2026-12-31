"""Original theorem and lemma statements with exact header, name and proof spans."""

from pathlib import Path
import re
from . import project_build as b, released_replay as rr
from .digest_offer import pin, check

HARNESS = Path(__file__).with_name("Extended436.lean")
HARNESS_DIGEST = "3a6ac90b6dc71bd5f303fdbaf0fde51e578d0fcb4aa3679c650724a458e7a91f"
FLAGS = {
    "InfinitaryCombinatorics": [],
    "DifferentialGeometry": b.FLAGS["DifferentialGeometry"],
}


def command(private, library, project, path):
    check(pin(HARNESS.read_bytes()) == HARNESS_DIGEST and project in FLAGS)
    check(re.fullmatch(project + r"/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean", path))
    args = b.eb.command(private, library)
    args[args.index(str(rr.HARNESS_FILE))] = str(HARNESS)
    check(args[-len(b.eb.FLAGS) :] == b.eb.FLAGS)
    return (
        args[: -len(b.eb.FLAGS)]
        + FLAGS[project]
        + ["-s8192", "--run", "/Replay.lean", path[:-5].replace("/", ".")]
    )


def smoke(private, guard):
    from . import transport as t
    import json

    guard()
    base = t.directory(private, "empty-extended76")
    check(not any(base.iterdir()))
    args = command(
        private, base, "InfinitaryCombinatorics", "InfinitaryCombinatorics/Smoke.lean"
    )
    raw = b"import Mathlib.Tactic.Lemma\n"
    req = []
    expected = {}
    for kind, name in (("theorem", "alpha"), ("lemma", "beta"), ("def", "gamma")):
        start = len(raw)
        raw += f"{kind} {name} : (let n := 1; n = 1) ".encode()
        a = len(raw)
        raw += b":= by rfl"
        req.append(f"{len(raw)} {name}")
        if kind != "def":
            expected[name] = [start, a, a + 2, a + 3, len(raw)]
        raw += b"\n"
    result = rr.call(args, "\n".join(req).encode() + b"\0" + raw)
    guard()
    check(
        result
        and not result.returncode
        and not result.stderr
        and result.stdout.endswith(b"COMPLETE\n")
    )
    rows = [
        json.loads(line[8:])
        for line in result.stdout.splitlines()
        if line.startswith(b"CHECKED ")
    ]
    check(len(rows) == 2 and {row[1]: row[0] for row in rows} == expected)
    return pin(result.stdout)


def targets(raw, rows):
    wanted = {}
    for q, x in rows:
        s = q["row"]["syntax"]
        start, a = s["statement"]
        head = raw[start:a].decode()
        m = re.match(
            r"^(?:@\[[^\n]*?\] +)?(?:public +)?(theorem|lemma) +([A-Za-z_][\w'?!]*)\s", head
        )
        if not m or m[2] != x["name"].split(".")[-1]:
            continue
        pos = start + len(head[: m.start(1)].encode())
        span = [pos, *s["assignment"], *s["term"]]
        check(span[-1] not in wanted and span[-1] == x["offsets"][-1])
        wanted[span[-1]] = (
            span,
            x["name"],
            rr.e.ej.digest(q["type"]),
            sorted(x["axioms"]),
            q["example_id"],
        )
    return wanted
