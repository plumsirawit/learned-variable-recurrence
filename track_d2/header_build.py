"""Build the pinned Lean parser-only import boundary helper."""

from pathlib import Path
import subprocess
from .night import OUT, active
from .corpus import sha
from .replay import LEAN


def build():
    active()
    d = OUT / "header2"
    d.mkdir(mode=0o700)
    path = Path(__file__).with_name("Header.lean")
    (d / path.name).write_bytes(path.read_bytes())
    lib = LEAN.parent.parent / "lib/lean"
    for cmd in [
        [LEAN, "-j1", "-c", "Header.c", path.name],
        [LEAN.with_name("leanc"), "-O2", "-DNDEBUG", "-c", "-o", "Header.o", "Header.c"],
        [
            "cc",
            "-o",
            "header",
            "Header.o",
            "-L" + str(lib),
            "-lleanshared",
            "-Wl,-rpath," + str(lib),
        ],
    ]:
        subprocess.run(cmd, cwd=d, check=True, timeout=90)
    print(sha(path), sha(d / "header"))


if __name__ == "__main__":
    build()
