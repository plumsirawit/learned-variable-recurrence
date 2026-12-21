"""Build an independent reference using project-relative file and module identities."""

from .build_scope import source
from .corpus import sha
from .night import active, OUT
from .replay import LEAN
import subprocess


def project():
    s = source()
    for old, new in [
        ("[queries, source]", "[file, queries, source]"),
        ('Parser.mkInputContext source "Main.lean"', "Parser.mkInputContext source file"),
        (
            "let opts := Elab.async.set {} false",
            """let main := ((file.dropEnd 5).toString.replace "/" ".").toName
  let opts := Elab.async.set {} false
  let opts := ((opts.setBool `autoImplicit false).set `maxSynthPendingDepth (3 : Nat)).setBool `pp.unicode.fun true""",
        ),
        ("(mainModule := `Main)", "(mainModule := main)"),
    ]:
        if s.count(old) != 1:
            raise ValueError("drift")
        s = s.replace(old, new)
    return s


def build():
    active()
    path = OUT / "project2"
    path.mkdir(mode=0o700)
    (path / "Project.lean").write_text(project())
    lib = LEAN.parent.parent / "lib/lean"
    for cmd in [
        [LEAN, "-j1", "-c", "Project.c", "Project.lean"],
        [LEAN.with_name("leanc"), "-O2", "-DNDEBUG", "-c", "-o", "Project.o", "Project.c"],
        [
            "cc",
            "-o",
            "project",
            "Project.o",
            "-L" + str(lib),
            "-lleanshared",
            "-Wl,-rpath," + str(lib),
        ],
    ]:
        subprocess.run(cmd, cwd=path, check=True, timeout=90)
    print(sha(path / "Project.lean"), sha(path / "project"))


if __name__ == "__main__":
    build()
