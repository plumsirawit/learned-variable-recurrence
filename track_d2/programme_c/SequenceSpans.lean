import Lean
open Lean

-- Flag explicit tactic controls and nested tactic blocks conservatively.
private partial def complexStep (stx : Syntax) : Bool :=
  stx.getKind == ``Lean.Parser.Tactic.tacticSeq ||
  stx.getKind == ``Lean.Parser.Term.byTactic ||
  (match stx with
   | .atom _ w => ["first", "try", "repeat", "fail_if_success", "<;>", "<|>",
     "any_goals", "all_goals", "case", "focus", "·", "solve", "iterate"].contains w
   | _ => false) || stx.getArgs.any complexStep

private partial def collect (stx : Syntax) (rows : Array Json) : Array Json := Id.run do
  let mut out := rows
  if stx.getKind == ``Lean.Parser.Term.byTactic &&
      stx[1].getKind == ``Lean.Parser.Tactic.tacticSeq &&
      stx[1][0].getKind == ``Lean.Parser.Tactic.tacticSeq1Indented then
    if let some span := stx.getRange? then
      let mut steps := #[]
      for t in stx[1][0][0].getSepArgs do
        if let some r := t.getRange? then
          steps := steps.push (.arr #[toJson r.start.byteIdx, toJson r.stop.byteIdx, toJson (complexStep t)] : Json)
      out := out.push (.arr #[toJson span.start.byteIdx, toJson span.stop.byteIdx, .arr steps])
  for child in stx.getArgs do
    out := collect child out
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
      rows := collect cmd rows
    output.putStrLn (Json.arr rows).compress
    output.flush
