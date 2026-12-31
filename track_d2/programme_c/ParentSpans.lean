import Lean
open Lean

-- Only accept unambiguous syntax before the value. Never elaborate input.
private partial def parts (s : Syntax) : Array Syntax := Id.run do
  if s.getKind == ``Lean.Parser.Command.declId ||
     s.getKind == ``Lean.Parser.Command.declValSimple then return #[s]
  return s.getArgs.flatMap parts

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
      if cmd.getKind != `lemma && cmd.getKind != ``Lean.Parser.Command.declaration then continue
      let #[name, val] := parts cmd | continue
      if name.getKind != ``Lean.Parser.Command.declId ||
          val.getKind != ``Lean.Parser.Command.declValSimple then continue
      let .ident _ spelling _ _ := name[0] | continue
      let some c := cmd.getRange? | continue
      let some n := name.getRange? | continue
      let some v := val.getRange? | continue
      rows := rows.push (.arr #[toJson c.start.byteIdx, toJson c.stop.byteIdx,
        toJson n.start.byteIdx, toJson v.start.byteIdx, toJson v.stop.byteIdx, .str spelling.toString])
    output.putStrLn (Json.arr rows).compress
    output.flush
