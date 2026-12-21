"""Compile the training-only statement probe from the pinned project frontend."""

import subprocess

from .build_project import project
from .corpus import sha
from .night import active, OUT
from .replay import LEAN


def source():
    code = project()
    helper = """
private partial def values (stx : Syntax) : Array Nat := Id.run do
  if stx.getKind == ``Lean.Parser.Command.declValSimple then
    if let some r := stx[0].getRange? then return #[r.stop.byteIdx]
    return #[]
  match stx with
  | .node _ _ xs => return xs.flatMap values
  | _ => return #[]

private partial def leaves (stx : Syntax) : Array Json := Id.run do
  match stx with
  | .node _ _ xs => return xs.flatMap leaves
  | .missing => return #[]
  | _ =>
    if let some r := stx.getRange? then
      return #[Json.arr #[toJson r.start.byteIdx, toJson r.stop.byteIdx]]
    return #[]

"""
    for old, new in [
        ("def inspectTarget (stop", helper + "def inspectTarget (command : Syntax) (stop"),
        ('("prior",Json.arr deps)', '("leaves",Json.arr (leaves command)),("values",toJson (values command))'),
        ("inspectTarget r.stop.byteIdx", "inspectTarget next.commands.back! r.stop.byteIdx"),
    ]:
        if code.count(old) != 1:
            raise ValueError("source")
        code = code.replace(old, new)
    return code


def main():
    active()
    folder = OUT / "screen_bound"
    folder.mkdir(mode=0o700)
    (folder / "Screen.lean").write_text(source())
    lib = LEAN.parent.parent / "lib/lean"
    for cmd in [
        [LEAN, "-j1", "-c", "Screen.c", "Screen.lean"],
        [LEAN.with_name("leanc"), "-O2", "-DNDEBUG", "-c", "-o", "Screen.o", "Screen.c"],
        [
            "cc",
            "-o",
            "screen",
            "Screen.o",
            "-L" + str(lib),
            "-lleanshared",
            "-Wl,-rpath," + str(lib),
        ],
    ]:
        subprocess.run(cmd, cwd=folder, check=True, timeout=90)
    print(sha(folder / "Screen.lean"), sha(folder / "screen"))


if __name__ == "__main__":
    main()
