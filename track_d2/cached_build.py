"""Build a same-parent, sequentially fed frontier reader from the cold probe."""

import subprocess
from .boundary_build import source as cold
from .corpus import sha
from .night import OUT, active
from .replay import LEAN


def source():
    s = cold()
    begin = s.index("unsafe def main")
    setup = s.index("  let src :=")
    loop = s.index("  repeat\n", setup)
    command = s.index("    let (done,", loop)
    emit = s.index("        unless cs.messages", command)
    finish = s.index("        return\n", emit)
    return (
        s[:begin]
        + """
def readChunk (stream : IO.FS.Stream) : IO (Option String) := do
  let line ← stream.getLine
  if line.isEmpty then return none
  let .ok (.str text) := Json.parse line | throw (IO.userError "frame")
  if text.isEmpty then throw (IO.userError "empty")
  return some text

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let stream ← IO.getStdin
  let some first ← readChunk stream | throw (IO.userError "first")
  let mut preludeText := first
"""
        + s[setup:loop]
        + """  let mut cached := false
  repeat
    let src := preludeText ++ "skip"
    let ctx := Parser.mkInputContext src "Main.lean"
"""
        + s[command:emit]
        + """        cached := true
"""
        + s[emit:finish]
        + """        (← IO.getStdout).flush
        let some chunk ← readChunk stream | return
        preludeText := preludeText ++ chunk
        continue
    if cached || cs.messages.hasErrors || done then throw (IO.userError "command")
    state := next
"""
    )


def build():
    active()
    d = OUT / "cached1"
    d.mkdir(mode=0o700)
    path = d / "Cached.lean"
    path.write_text(source())
    lib = LEAN.parent.parent / "lib/lean"
    for cmd in [
        [LEAN, "-j1", "-c", "Cached.c", path.name],
        [LEAN.with_name("leanc"), "-O2", "-DNDEBUG", "-c", "-o", "Cached.o", "Cached.c"],
        [
            "cc",
            "-o",
            "cached",
            "Cached.o",
            "-L" + str(lib),
            "-lleanshared",
            "-Wl,-rpath," + str(lib),
        ],
    ]:
        subprocess.run(cmd, cwd=d, check=True, timeout=90)
    print(sha(path), sha(d / "cached"))


if __name__ == "__main__":
    build()
