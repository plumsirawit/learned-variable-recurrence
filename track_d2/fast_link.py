"""Relink the pinned Lean C outputs with position-independent data references."""

from pathlib import Path
import subprocess
import os
import json
from .cpu_budget import reserve
from .native87 import PRIVATE, guard, sha
from .shards import require
from .custody_return import immutable
from .e_opt import OUT, measure, STAGES
from track_e import project_replay as pr
from track_e.digest_offer import pin, encode

BUILD = "9cc5abccf4bb102211dde0fc2e88f0efa2e1996f76abcdc769fb4d1770d95d7d"


def relink():
    guard()
    base, _ = pr.eb.trees(PRIVATE)
    require(sha(OUT / "fast_build.json") == BUILD)
    info = json.loads((OUT / "fast_build.json").read_bytes())
    require(sha(Path("/usr/bin/cc")) == info["cc"])
    folder = pr.t.private(PRIVATE / "fast23")
    src = pr.t.private(folder / ("native" + info["label"]))
    headers = {
        str(f.relative_to(src / "include/lean")): sha(f)
        for f in (src / "include/lean").rglob("*.h")
    }
    require(pin(encode(headers)) == info["headers"])
    dest = folder / "linked"
    dest.mkdir(mode=0o700)
    result = {}
    for project, entry in info["binaries"].items():
        guard()
        file = src / (project + ".c")
        require(sha(file) == entry["source"])
        with measure(project):
            subprocess.run(
                [
                    "/usr/bin/cc",
                    "-O2",
                    "-DNDEBUG",
                    "-fPIC",
                    "-rdynamic",
                    "-I" + str(src / "include"),
                    str(file),
                    "-L" + str(base / "lib/lean"),
                    "-lleanshared",
                    "-Wl,-rpath,/rt/lib/lean",
                    "-o",
                    str(dest / project),
                ],
                check=True,
                env={"PATH": "/usr/bin:/bin", "TMPDIR": str(dest)},
                timeout=20,
            )
        result[project] = sha(dest / project)
    return dict(
        binaries=result,
        build=BUILD,
        linker=sha(Path(__file__)),
        stages=STAGES,
        uses=[],
        admitted=0,
    )


if __name__ == "__main__":
    with reserve("eo_fastpic2", 65, 1):
        result = relink()
        guard()
        immutable(
            OUT / "fast_link.json",
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
        print(sha(OUT / "fast_link.json"))
