import Lean
open Lean

-- A second independent lexing pass for cross-version contest files. Only
-- collect post-name tokens before the first possible proof or assignment.
private def prefixTokens (env : Environment) (raw : String) : Array String := Id.run do
  let ctx := Parser.mkInputContext raw "Candidate.lean"
  let table := Parser.getTokenTable env
  let mut s := Parser.whitespace.run ctx {env := env, options := {}} table (Parser.mkParserState raw)
  let mut tokens := #[]
  repeat
    if ctx.atEnd s.pos then return #[]
    let next := (Parser.tokenFn []).run ctx {env := env, options := {}} table s
    if next.pos <= s.pos || next.errorMsg.isSome then
      if tokens.size >= 4 then return tokens.extract 2 tokens.size
      return #[]
    s := next
    let some r := s.stxStack.back.getRange? | return #[]
    let token := String.Pos.Raw.extract raw r.start r.stop
    if token == ":=" || token == "by" then
      if tokens.size < 4 then return #[]
      return tokens.extract 2 tokens.size
    if #["where", "sorry", "admit", "proof", "tactic", "exact"].contains token then return #[]
    if token.startsWith "\"" then return #[]
    tokens := tokens.push token
  return #[]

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
    output.putStrLn (toJson (prefixTokens env raw)).compress
    output.flush
