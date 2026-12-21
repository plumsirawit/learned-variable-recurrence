"""Instrument only direct proof uses of approved imported declarations in the pinned probe."""

from .build_project import project
from .corpus import sha
from .night import OUT, active
from .replay import LEAN
import subprocess


def source():
    s = project()
    start = s.index("    let some (.thmInfo _) := prev.find?")
    end = s.index("  let us := (List.range thm.levelParams", start)
    s = (
        s[:start]
        + """    let some idx := prev.getModuleIdxFor? dep | continue
    let owner := prev.header.moduleNames[idx.toNat]!.toString
    if !approved.contains (owner ++ " " ++ dep.toString) then continue
    let some ci := prev.find? dep | continue
    let repr := match ci with
      | .axiomInfo _ => "signature"
      | .thmInfo _ => "theorem"
      | _ => "unsupported"
    if repr == "unsupported" then continue
    if ci.type.hasSorry || ci.type.hasMVar || ci.type.hasFVar || ci.type.hasLooseBVars then continue
    let us := (List.range ci.levelParams.length).map (fun i => Level.param (.num .anonymous i))
    let ty := ci.type.instantiateLevelParams ci.levelParams us
    let sig := Json.arr #[toJson us.length, typ ty]
    deps := deps.push (Json.arr #[toJson dep.toString, toJson owner, toJson repr, sig])
"""
        + s[end:]
    )
    for old, new in [
        ("def inspectTarget (stop", "def inspectTarget (approved : Std.HashSet String) (stop"),
        ("inspectTarget r.stop.byteIdx", "inspectTarget approved r.stop.byteIdx"),
        ("let [file, queries, source]", "let [profile, file, queries, source]"),
        (
            "let mut wanted",
            """let allow ← IO.FS.readFile "approved.txt"
  let approved := Std.HashSet.ofList (allow.splitOn "\\n")
  let mut wanted""",
        ),
        (
            "let ctx := Parser.mkInputContext source file",
            'let ctx := Parser.mkInputContext source (if profile == "path" then file else "Main.lean")',
        ),
        ("let opts := ((opts.setBool", 'let opts := if profile == "path" then ((opts.setBool'),
        ("pp.unicode.fun true", "pp.unicode.fun true else opts"),
        ("(mainModule := main)", '(mainModule := if profile == "path" then main else `Main)'),
    ]:
        if s.count(old) != 1:
            raise ValueError(old)
        s = s.replace(old, new)
    return s


def build():
    active()
    root = OUT / "edge_tool"
    root.mkdir(mode=0o700)
    (root / "Edges.lean").write_text(source())
    lib = LEAN.parent.parent / "lib/lean"
    for cmd in [
        [LEAN, "-j1", "-c", "Edges.c", "Edges.lean"],
        [LEAN.with_name("leanc"), "-O2", "-DNDEBUG", "-c", "-o", "Edges.o", "Edges.c"],
        ["cc", "-o", "edges", "Edges.o", "-L" + str(lib), "-lleanshared", "-Wl,-rpath," + str(lib)],
    ]:
        subprocess.run(cmd, cwd=root, check=True, timeout=90)
    print(sha(root / "Edges.lean"), sha(root / "edges"))


if __name__ == "__main__":
    build()
