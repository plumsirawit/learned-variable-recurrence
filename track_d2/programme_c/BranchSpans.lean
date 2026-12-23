import Lean
open Lean

-- Mark syntactic containment for review only. Never elaborate the source.
private partial def scan (node : Syntax) (rows : Array Json) : Array Json := Id.run do
  let mut out := rows
  if let some (Syntax.atom _ word) := node.getArgs[0]? then
    if ["first", "fail_if_success", "try", "repeat"].contains word then
      if let some r := node.getRange? then
        out := out.push (.arr #[toJson r.start.byteIdx, toJson r.stop.byteIdx, .str word])
  for child in node.getArgs do
    out := scan child out
  return out

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules #[{module := `Mathlib}] {} (loadExts := true)
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line == "" then break
    let .ok (.str raw) := Json.parse line | throw (IO.userError "frame")
    let ctx := Parser.mkInputContext raw "Input.lean"
    let (_, ps, _) ← Parser.parseHeader ctx
    let mut s := ps
    let mut rows : Array Json := #[]
    repeat
      let (cmd, next, log) := Parser.parseCommand ctx {env := env, options := {}} s {}
      if Parser.isTerminalCommand cmd then break
      if next.pos <= s.pos then throw (IO.userError "progress")
      s := next
      if log.hasErrors || cmd.hasMissing then continue
      rows := scan cmd rows
    output.putStrLn (Json.arr rows).compress
    output.flush
