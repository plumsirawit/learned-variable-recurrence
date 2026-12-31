"""Isolated source builds of missing joint modules. No proof or role inference."""

import json
import os
from pathlib import Path
from graphlib import TopologicalSorter
from .cpu_budget import reserve
from .native87 import guard, PRIVATE, sha
from .e_opt import measure, STAGES, OUT
from .custody_return import immutable
from .shards import require
from track_e import fast_joint as f
from track_e.digest_offer import pin, encode
from track_e import transport as t

PIN = "5c640a0290f0d19232c9872b6c29a4c1a757e62ba3c87aa8250569bf31ee2550"


def reconstruct():
    require(sha(Path(f.__file__)) == PIN)
    results = {}

    def visit(project, origin, idx, expected, reach, token, deps):
        guard()
        key = pin(encode([f.PLAN, PIN, sha(Path(__file__)), token, reach]))
        base = t.directory(PRIVATE, "joint-" + key)
        lib = t.directory(base, "library")
        out = t.directory(base, "out")
        built = {}
        fresh = 0
        old = t.private(PRIVATE / ("verified87-" + token) / "library")
        with measure(project):
            for path in TopologicalSorter(reach).static_order():
                guard()
                require(set(reach[path]) <= built.keys())
                folder = lib
                for part in Path(path).parent.parts:
                    folder = t.directory(folder, part)
                if path in deps:
                    src = old / Path(path).parent
                else:
                    with measure(project + str(fresh)):
                        result = f.r.audit.compiler.compile_one(
                            PRIVATE,
                            guard,
                            project,
                            origin,
                            idx,
                            lib,
                            out,
                            path,
                            expected[path],
                        )
                        require(not isinstance(result, str))
                        src, doc = result
                        require(
                            doc["source"] == idx[path]
                            and doc["files"] == expected[path]
                        )
                    fresh += 1
                for name, h in expected[path].items():
                    data = t.read(src, name)
                    require(pin(data) == h and t.put(folder, name, data) == h)
                built[path] = dict(source=idx[path], files=expected[path])
        with measure(project + "_readback"):
            files = set()
            for path, entry in built.items():
                guard()
                for name, h in entry["files"].items():
                    folder = lib / Path(path).parent
                    require(pin(t.read(folder, name)) == h)
                    files.add(folder / name)
            all_paths = set(lib.rglob("*"))
            require(not any(p.is_symlink() for p in all_paths))
            actual = {p for p in all_paths if not p.is_dir()}
            require(files <= actual)
            # Transport retains one synced temporary hard link per published file.
            pending = actual - files
            require(
                len(pending) == len(files)
                and all(p.name.startswith(".pending-") for p in pending)
            )
            require(all(p.is_file() and p.stat().st_nlink == 2 for p in actual))

            def identities(paths):
                return {(p.parent, p.stat().st_dev, p.stat().st_ino) for p in paths}

            require(
                identities(pending) == identities(files)
                and len(identities(files)) == len(files)
            )
            require(built.keys() == reach.keys())
            receipt = t.put(base, "inventory.json", encode(built))
        results[project] = dict(
            key=key,
            inventory=receipt,
            fresh=fresh,
            modules=len(built),
            files=len(files),
        )

    with measure("total"):
        cap = f.estimate(PRIVATE, guard, visit=visit)
        require(
            cap
            == json.loads(
                (
                    PRIVATE.parent / "lvr-track-e/reports/track_e/fast_capacity.json"
                ).read_bytes()
            )
        )
    return dict(
        builds=results,
        plan=f.PLAN,
        implementation=sha(Path(__file__)),
        consumer=PIN,
        stages=STAGES,
        admitted=0,
        uses=[],
        training_authorization=False,
    )


if __name__ == "__main__":
    require(
        len(os.sched_getaffinity(0)) == 1 and os.environ["CUDA_VISIBLE_DEVICES"] == ""
    )
    with reserve("eo_fastgap2", 385, 1):
        guard()
        result = reconstruct()
        guard()
        immutable(
            OUT / "fast_gap.json",
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
