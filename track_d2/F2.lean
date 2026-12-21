import Lean

open Lean Lean.Elab

partial def sameTree : Syntax → Syntax → Bool
  | .missing, .missing => true
  | .atom _ a, .atom _ b => a == b
  | .ident _ a i _, .ident _ b j _ => a.toString == b.toString && i == j
  | .node _ k xs, .node _ l ys =>
    k == l && xs.size == ys.size && (xs.zip ys).all (fun (x,y) => sameTree x y)
  | _, _ => false

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let data ← (← IO.getStdin).readToEnd
  let [source, cleaned] := data.splitOn "\x00" | throw (IO.userError "expected pair")
  unless source.utf8ByteSize == cleaned.utf8ByteSize do throw (IO.userError "changed length")
  let ctx := Parser.mkInputContext source "Main.lean"
  let alt := Parser.mkInputContext cleaned "Main.lean"
  let (header, ps, msgs) ← Parser.parseHeader ctx
  let (env, msgs) ← processHeader header {} msgs ctx (mainModule := `Main)
  let mut state : Frontend.State := {commandState := Command.mkState env msgs {}, parserState := ps, cmdPos := ps.pos}
  let mut checks := 0
  repeat
    let st := state.commandState
    let scope := st.scopes.head!
    let pmctx := {env := st.env, options := scope.opts, currNamespace := scope.currNamespace, openDecls := scope.openDecls : Parser.ParserModuleContext}
    let (other, after, log) := Parser.parseCommand ctx pmctx state.parserState {}
    let (done, next) ← (Frontend.processCommand.run {inputCtx := alt}).run state
    let orig := next.commands.back!
    if !done then
      if log.hasErrors || next.parserState.pos != after.pos || !sameTree orig other then
        throw (IO.userError s!"changed command {checks}")
      if let some r := orig.getRange? then
        if orig.getKind == ``Lean.Parser.Command.declaration then
          let decl := orig[1]
          if let some b := decl.getRange? then
            IO.println s!"F2_RANGE {b.start.byteIdx} {b.stop.byteIdx} {decl.getKind}"
        else
          IO.println s!"F2_RANGE {r.start.byteIdx} {r.stop.byteIdx} {orig.getKind}"
      checks := checks+1
    state := next
    if done then break
  if state.commandState.messages.hasErrors then
    throw (IO.userError "source elaboration errors")
  IO.println s!"F2_CHECKED {checks}"
