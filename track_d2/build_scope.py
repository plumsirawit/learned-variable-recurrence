"""Build the exact-name variant of the pinned structural probe under a fresh path."""

from pathlib import Path
import subprocess

from .corpus import sha
from .night import OUT, active
from .targets import SRC, LEAN


def source():
    path = Path(__file__).with_name("Targets.lean")
    if sha(path) != SRC:
        raise ValueError("original analyzer changed")
    substitutions = [
        ("(target : String) (prev env", "(target : String) (ns : Name) (prev env"),
        (
            "let names := env.checked",
            """let expected := if ns.isAnonymous then target else ns.toString ++ "." ++ target
  let names := env.checked""",
        ),
        ('(n.toString == target || n.toString.endsWith ("." ++ target))', "n.toString == expected"),
        (
            "inspectTarget r.stop.byteIdx name state.commandState.env cs.env",
            """let some scope := state.commandState.scopes.head? | throw (IO.userError "scope")
        inspectTarget r.stop.byteIdx name scope.currNamespace state.commandState.env cs.env""",
        ),
    ]
    s = path.read_text()
    for old, new in substitutions:
        if s.count(old) != 1:
            raise ValueError("source drift")
        s = s.replace(old, new)
    return s


def build():
    active()
    path = OUT / "qualified"
    path.mkdir(mode=0o700)
    (path / "Qualified.lean").write_text(source())
    lib = LEAN.parent.parent / "lib/lean"
    for cmd in [
        [LEAN, "-j1", "-c", "Qualified.c", "Qualified.lean"],
        [LEAN.with_name("leanc"), "-O2", "-DNDEBUG", "-c", "-o", "Qualified.o", "Qualified.c"],
        [
            "cc",
            "-o",
            "qualified",
            "Qualified.o",
            "-L" + str(lib),
            "-lleanshared",
            "-Wl,-rpath," + str(lib),
        ],
    ]:
        subprocess.run(cmd, cwd=path, check=True, timeout=90)
    print(sha(path / "Qualified.lean"), sha(path / "qualified"))


if __name__ == "__main__":
    build()
