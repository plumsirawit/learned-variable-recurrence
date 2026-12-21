import Lean
open Lean

-- Read parser signatures only. Never execute or elaborate source commands.
private partial def leaves (stx : Syntax) : Array String := Id.run do
  match stx with
  | .node _ _ xs => return xs.flatMap leaves
  | .ident _ raw _ _ => return #[raw.toString]
  | .atom _ s => return #[s]
  | .missing => return #[""]

private partial def signatures (stx : Syntax) : Array Syntax := Id.run do
  if stx.getKind == ``Lean.Parser.Command.declSig then return #[stx]
  if stx.getKind == ``Lean.Parser.Command.declValSimple then return #[]
  return stx.getArgs.flatMap signatures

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
    let ctx := Parser.mkInputContext raw "Header.lean"
    let (_, ps, _) ← Parser.parseHeader ctx
    let mut s := ps
    let mut rows : Array Json := #[]
    let mut errors := 0
    repeat
      let (cmd, next, log) := Parser.parseCommand ctx {env := env, options := {}} s {}
      if Parser.isTerminalCommand cmd then break
      if next.pos <= s.pos then throw (IO.userError "progress")
      s := next
      if log.hasErrors then errors := errors + 1
      if cmd.getKind == `lemma || (cmd.getKind == ``Lean.Parser.Command.declaration &&
          cmd[1].getKind == ``Lean.Parser.Command.«theorem») then
        let #[sig] := signatures cmd | continue
        let toks := (leaves sig).filter (· != "")
        if sig.hasMissing || toks.isEmpty || toks.contains "by" then continue
        rows := rows.push (toJson toks)
    output.putStrLn (Json.arr #[toJson errors, .arr rows]).compress
    output.flush
