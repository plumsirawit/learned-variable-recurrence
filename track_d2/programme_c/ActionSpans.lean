import Lean
open Lean

-- Compare only original syntax. Never execute the supplied commands.
private partial def same (a b : Syntax) : Bool :=
  match a, b with
  | .node _ k xs, .node _ l ys =>
    k == l && xs.size == ys.size && (xs.zip ys).all (fun (x,y) => same x y)
  | .ident _ x n _, .ident _ y m _ => n == m && x.toString == y.toString
  | .atom _ x, .atom _ y => x == y
  | _, _ => false

private abbrev Queries := Std.HashMap Nat (Array (Nat × Syntax))

private partial def visit (cmd node : Syntax) (qs : Queries) (hits : Array Json) : Array Json := Id.run do
  let mut ans := hits
  if let some r := node.getRange? then
    if let some tests := qs[r.start.byteIdx]? then
      if let some c := cmd.getRange? then
        for (i,label) in tests do
          if same node label then
            ans := ans.push (toJson #[i,r.stop.byteIdx,c.start.byteIdx,c.stop.byteIdx])
  for child in node.getArgs do
    ans := visit cmd child qs ans
  return ans

private def inspectFile (allCommands : Bool) (env : Environment) (src : String) (tests : Array (Nat × String)) : IO Json := do
  let mut qs : Queries := {}
  let mut parsed : Array Nat := #[]
  for i in [:tests.size] do
    let (off,action) := tests[i]!
    if let .ok label := Parser.runParserCategory env `tactic action then
      if !label.hasMissing then
        parsed := parsed.push i
        qs := qs.insert off ((qs.getD off #[]).push (i,label))
  let ctx := Parser.mkInputContext src "Input.lean"
  let (_, ps, msgs) ← Parser.parseHeader ctx
  let mut s := ps
  let mut hits := #[]
  let mut commands : Array Json := #[]
  let mut errs := if msgs.hasErrors then 1 else 0
  repeat
    let (cmd,next,log) := Parser.parseCommand ctx {env := env, options := {}} s {}
    if Parser.isTerminalCommand cmd then break
    if next.pos <= s.pos then throw (IO.userError "progress")
    s := next
    let bad := log.hasErrors || cmd.hasMissing
    let decl := cmd.getKind == ``Lean.Parser.Command.declaration
    let thm := cmd.getKind == `lemma || (decl && cmd[1].getKind == ``Lean.Parser.Command.«theorem»)
    if allCommands then
      if let some r := cmd.getRange? then
        let kind := if bad then 0 else if thm then 1 else if decl then 2 else 3
        commands := commands.push (toJson #[r.start.byteIdx,r.stop.byteIdx,kind])
    if bad then
      errs := errs + 1
      continue
    if thm || allCommands then
      hits := visit cmd cmd qs hits
  if allCommands then return .arr #[toJson errs,toJson parsed,.arr hits,.arr commands]
  return .arr #[toJson errs,toJson parsed,.arr hits]

unsafe def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules #[{module := `Mathlib}] {} (loadExts := true)
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line == "" then break
    let .ok j := Json.parse line | throw (IO.userError "frame")
    let .ok (src,tests) := fromJson? (α := String × Array (Nat × String)) j
      | throw (IO.userError "request")
    output.putStrLn (← inspectFile (args == ["allCommands"]) env src tests).compress
    output.flush
