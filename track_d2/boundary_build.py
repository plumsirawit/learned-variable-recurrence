"""Build the pinned Lean unsolved action-boundary helper."""

from pathlib import Path
import subprocess
from .night import OUT, active
from .corpus import sha
from .replay import LEAN


def source():
    path = Path(__file__).with_name("Initial.lean")
    if sha(path) != "17b8d9a2cac349b16dd92b115f14d243039ad8517b54000e346ebf3a804ee703":
        raise ValueError("probe")
    text = path.read_text()
    for a, b in [
        ('"by skip"', '"skip"'),
        ("Lean.Parser.Term.byTactic", "Lean.Parser.Tactic.skip"),
        ("D2_INITIAL", "D2_BOUNDARY"),
    ]:
        if text.count(a) != 1:
            raise ValueError("template")
        text = text.replace(a, b)
    return text


def build():
    active()
    d = OUT / "boundary1"
    d.mkdir(mode=0o700)
    path = Path(__file__).with_name("Boundary.lean")
    path = d / path.name
    path.write_text(source())
    lib = LEAN.parent.parent / "lib/lean"
    for cmd in [
        [LEAN, "-j1", "-c", "Boundary.c", path.name],
        [LEAN.with_name("leanc"), "-O2", "-DNDEBUG", "-c", "-o", "Boundary.o", "Boundary.c"],
        [
            "cc",
            "-o",
            "boundary",
            "Boundary.o",
            "-L" + str(lib),
            "-lleanshared",
            "-Wl,-rpath," + str(lib),
        ],
    ]:
        subprocess.run(cmd, cwd=d, check=True, timeout=90)
    print(sha(path), sha(d / "boundary"))


if __name__ == "__main__":
    build()
