import Lean
open Lean

def main : IO Unit := do
  let raw ← (← IO.getStdin).readToEnd
  let ctx := Parser.mkInputContext raw "Main.lean"
  let (header, _, msgs) ← Parser.parseHeader ctx
  if msgs.hasErrors then throw (IO.userError "invalid header")
  let some r := header.raw.getRange? | throw (IO.userError "missing imports")
  IO.println s!"HEADER {r.stop.byteIdx}"
