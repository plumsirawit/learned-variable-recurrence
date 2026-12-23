"""Build the local Project436 verifier, using headers from the pinned release."""

import os
from pathlib import Path
import subprocess as sp
import tarfile
import sys

from .cpu_budget import reserve
from .native87 import PRIVATE, guard, sha
from .shards import require
from .e_opt import measure, STAGES, OUT
from .custody_return import immutable
import json


def build(label):
    from track_e import project_replay as pr, project_build as b, prepare87
    from track_e.digest_offer import pin, encode

    guard()
    require(label.isdigit() and len(label) <= 3)
    base, _ = pr.eb.trees(PRIVATE)
    work = pr.t.directory(PRIVATE, "fast23")
    out = work / ("native" + label)
    out.mkdir(mode=0o700)
    archive = PRIVATE / "released_compilers" / pr.eb.ea.ARCHIVE
    with measure("pin"):
        require(
            sha(archive) == pr.eb.ea.ARCHIVE and sha(pr.HARNESS) == pr.HARNESS_DIGEST
        )
        prepare87.runtime(PRIVATE, guard)
    headers = {}
    with measure("headers"):
        with sp.Popen(["/usr/bin/zstd", "-qdc", archive], stdout=sp.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as stream:
                for member in stream:
                    prefix = "lean-4.36.0-linux/include/lean/"
                    if not member.name.startswith(prefix) or not member.name.endswith(
                        ".h"
                    ):
                        continue
                    guard()
                    name = member.name[len(prefix) :]
                    require(
                        name
                        and ".." not in Path(name).parts
                        and not name.startswith("/")
                    )
                    require(
                        member.isfile()
                        and (
                            member.size == 0
                            if name == "lean_libuv.h"
                            else 0 < member.size < 4 << 20
                        )
                    )
                    path = out / "include" / "lean" / name
                    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    immutable(path, stream.extractfile(member).read())
                    headers[name] = sha(path)
            while proc.stdout.read(1 << 20):
                guard()
        require(proc.returncode == 0 and "lean.h" in headers)
    immutable(out / "Project436.lean", pr.HARNESS.read_bytes())
    bins = {}
    for project in ("DifferentialGeometry", "Nyll"):
        with measure(project):
            source = project + ".c"
            for args in (
                [
                    base / "bin/lean",
                    "-j1",
                    *b.FLAGS[project],
                    "-s8192",
                    "-c",
                    source,
                    "Project436.lean",
                ],
                [
                    "/usr/bin/cc",
                    "-O2",
                    "-DNDEBUG",
                    "-Iinclude",
                    source,
                    "-L" + str(base / "lib/lean"),
                    "-lleanshared",
                    "-Wl,-rpath,/rt/lib/lean",
                    "-o",
                    project,
                ],
            ):
                guard()
                sp.run(
                    args,
                    cwd=out,
                    env={
                        "PATH": "/usr/bin:/bin",
                        "LEAN_NUM_THREADS": "1",
                        "TMPDIR": str(out),
                    },
                    timeout=40,
                    check=True,
                )
            bins[project] = dict(
                binary=sha(out / project),
                source=sha(out / source),
                options=b.FLAGS[project],
            )
    return dict(
        archive=pr.eb.ea.ARCHIVE,
        compiler=sha(base / "bin/lean"),
        cc=sha(Path("/usr/bin/cc")),
        harness=pr.HARNESS_DIGEST,
        headers=pin(encode(headers)),
        binaries=bins,
        stages=STAGES,
        builder=sha(Path(__file__)),
        label=label,
        admitted=0,
        uses=[],
    )


if __name__ == "__main__":
    with reserve("eo_fastbuild" + sys.argv[1], 205, 1):
        doc = build(sys.argv[1])
        guard()
        immutable(
            OUT / "fast_build.json",
            (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode(),
        )
        print(sha(OUT / "fast_build.json"))
