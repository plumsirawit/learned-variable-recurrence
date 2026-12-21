"""Same source bytes, imports and process options. Compare stdin to the canonical project path."""

from collections import Counter
import json
import subprocess

from .cohort3 import documents, binding
from .corpus import sha
from .frontier import W, digest, inputs, MANIFEST
from .night import active, OUT
from .option_probe import FLAGS
from .release_audit import write
from .replay import LEAN, LIBS


def check(raw, path, flags, file):
    active()
    root = W / "runtime"
    if (root / path).read_bytes() != raw.encode():
        raise ValueError("source")
    p = subprocess.run(
        [
            "prlimit",
            "--as=34359738368",
            "--cpu=110",
            "--",
            str(LEAN),
            "-j1",
            *flags,
            path if file else "--stdin",
        ],
        input="" if file else raw,
        text=True,
        capture_output=True,
        timeout=140,
        cwd=root,
        env=dict(LEAN_PATH=LIBS, PATH=str(LEAN.parent) + ":/usr/bin:/bin"),
    )
    return dict(
        clean=not (p.returncode or p.stderr or "sorry" in p.stdout), log=digest(p.stdout + p.stderr)
    )


def main():
    active()
    ids = {3425, 2465, 2112, 2109, 1393, 2505}
    pins = inputs(MANIFEST)
    rows = []
    for i, s, rs in documents({"dense", "sft"}):
        if i not in ids:
            continue
        rows.append(
            dict(
                module=i,
                parents=len(rs),
                source=digest(s),
                checks=[check(s, pins[i][0], f, b) for f in [[], FLAGS] for b in [False, True]],
            )
        )
    if len(rows) != len(ids):
        raise ValueError("coverage")
    obj = dict(
        **binding(),
        flags=FLAGS,
        project=sha(W / "runtime/lakefile.lean"),
        rows=write(OUT / "module_pilot.json", rows),
        uses=[],
        counts=Counter("".join("1" if a["clean"] else "0" for a in r["checks"]) for r in rows)
    )
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main()
