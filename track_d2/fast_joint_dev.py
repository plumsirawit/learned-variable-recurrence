"""E-Fast paired development replay only. Keep all admissions and validation closed."""

import json
import os
import sys
from pathlib import Path

from . import fast_trial as ft
from .e_opt import OUT, measure, STAGES
from .native87 import guard, PRIVATE, sha
from .cpu_budget import reserve
from .custody_return import immutable
from .shards import require
from track_e import fast_rows, project_owner as owner, transport as t
from track_e.digest_offer import pin, encode

GAP = "724b3372f038aacbd3ae1a8600430a14bf5c1b0f2b418afdfd5397ff9930b9b4"
ROWS = "caa470a17a56ff713cc8bbbc5dfde42826100e4d0bf1194f19c424f9e7699910"
TRIAL = "ce5aa2e4350f76165b50286fda22270b9efd60402fd75e75e81c120be0f943d8"
JOIN = "e945bccb90171b33ef68c0d05833d5dac70506f04e0d213cdf3b0bbb6f04a67e"


def verified():
    guard()
    require(sha(Path(ft.__file__)) == TRIAL and sha(Path(fast_rows.__file__)) == JOIN)
    raw = (OUT / "fast_gap.json").read_bytes()
    require(pin(raw) == GAP)
    gap = json.loads(raw)
    require(
        gap["plan"] == fast_rows.f.PLAN
        and sha(Path(fast_rows.f.__file__)) == gap["consumer"]
    )
    require(ft.prepare87.runtime(PRIVATE, guard) == ft.prepare87.manifest()["runtime"])
    require(sha(owner.HARNESS) == owner.OWNER)
    roots = {}
    indices = {}
    for project, item in gap["builds"].items():
        root = t.private(PRIVATE / ("joint-" + item["key"]))
        lib = t.private(root / "library")
        inv = t.read(root, "inventory.json")
        require(pin(inv) == item["inventory"])
        built = json.loads(inv)
        files = set()
        for path, rec in built.items():
            guard()
            folder = lib / Path(path).parent
            for name, digest in rec["files"].items():
                require(pin(t.read(folder, name)) == digest)
                files.add(folder / name)
        paths = set(lib.rglob("*"))
        require(not any(p.is_symlink() for p in paths))
        actual = {p for p in paths if not p.is_dir()}
        require(len(files) == item["files"] and files <= actual)
        pending = actual - files
        require(
            len(pending) == len(files)
            and all(p.name.startswith(".pending-") for p in pending)
        )
        require(all(p.is_file() and p.stat().st_nlink == 2 for p in actual))

        def keys(seq):
            return {(p.parent, p.stat().st_dev, p.stat().st_ino) for p in seq}

        require(len(keys(files)) == len(files) and keys(pending) == keys(files))
        revision = ft.prepare87.manifest()["inputs"][project]["revision"]
        roots[project] = (root, t.private(PRIVATE / ("recovery87-" + revision)))
        indices[project] = built
    return roots, indices, ft.inputs()[1]


def owners(rows, roots, indices, *, capture=None):
    reports = []
    found = set()
    for row in rows:
        guard()
        project, path = row["project"], row["path"]
        root, _ = roots[project]
        wanted = row["owners"]
        args = ft.pr.command(PRIVATE, root / "library", project, path)
        args[args.index(str(ft.pr.HARNESS))] = str(owner.HARNESS)
        result = ft.pr.rr.call(args, "\n".join(sorted(wanted)).encode())
        require(result is not None and result.returncode == 0 and not result.stderr)
        rec = owner.parse(result.stdout, wanted, args[-1], indices[project])
        require(found.isdisjoint(rec["ok"]) and len(rec["ok"]) == len(wanted))
        found.update(rec["ok"])
        if capture is not None:
            capture[path] = rec
        reports.append(rec)
    return dict(
        matches=len(found),
        identities=pin(encode(sorted(found))),
        evidence=pin(encode(reports)),
    )


def run():
    with measure("bind"):
        rows = fast_rows.development(PRIVATE, guard)
        require(pin(encode(rows)) == ROWS)
    with measure("setup"):
        roots, indices, binaries = verified()
        for row in rows:
            require(indices[row["project"]][row["path"]]["source"] == row["source"])
    with measure("controls"):
        lib = roots["DifferentialGeometry"][0]
        checks = ft.controls(None, lib)
        require(checks == ft.controls(binaries["DifferentialGeometry"], lib))
    with measure("owners"):
        matched = owners(rows, roots, indices)
    rounds = []
    for order in ([False, True], [True, False]):
        pair = []
        for native in order:
            arm = ft.arm(rows, roots, binaries, native)
            print(
                len(rounds),
                native,
                arm["group_cpu_s"],
                arm["errors"],
                arm["matches"],
                flush=True,
            )
            require(
                not arm["errors"]
                and arm["attempts"]
                == arm["requests"]
                == arm["matches"]
                == matched["matches"]
                == 49
            )
            require(arm["identities"] == matched["identities"])
            pair.append(arm)
        require(pair[0]["outputs"] == pair[1]["outputs"])
        rounds.append(pair)
        rows.reverse()
    with measure("readback"):
        require(verified() == (roots, indices, binaries))
    return dict(
        plan=fast_rows.f.PLAN,
        join=JOIN,
        trial=TRIAL,
        rows=ROWS,
        implementation=sha(Path(__file__)),
        gap=GAP,
        controls=pin(encode(checks)),
        owners=matched,
        rounds=rounds,
        stages=STAGES,
        admitted=0,
        uses=[],
        training_authorization=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(
        label.isdigit()
        and len(os.sched_getaffinity(0)) == 1
        and os.environ["CUDA_VISIBLE_DEVICES"] == ""
    )
    with reserve("eo_fastjointdev" + label, 385, 1):
        with measure("total"):
            report = run()
        guard()
        immutable(
            OUT / "fast_joint_dev.json",
            (json.dumps(report, sort_keys=True, indent=2) + "\n").encode(),
        )
