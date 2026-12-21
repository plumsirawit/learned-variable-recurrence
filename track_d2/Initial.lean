import Lean

open Lean Lean.Elab

-- A single, deliberately unsolved last command. Never certifies a theorem.
def emitInitial (tree : InfoTree) (i j : Nat) : IO Unit := do
  tree.visitM' (postNode := fun ci it _ => do
    let .ofTacticInfo t := it | return
    let some p := ci.parentDecl? | return
    let some r := t.stx.getRange? (canonicalOnly := true) | return
    unless r.start.byteIdx == i && r.stop.byteIdx == j &&
           t.stx.getKind == ``Lean.Parser.Term.byTactic do return
    let before := { ci with mctx := t.mctxBefore }
    let b := (← before.ppGoals t.goalsBefore).pretty 120
    let obj := Json.mkObj [("name", toJson p.toString), ("before", toJson b),
      ("goals", toJson t.goalsBefore.length)]
    IO.println s!"D2_INITIAL {obj.compress}")

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let preludeText ← (← IO.getStdin).readToEnd
  let src := preludeText ++ "by skip"
  let ctx := Parser.mkInputContext src "Main.lean"
  let (header, ps, msgs) ← Parser.parseHeader ctx
  let opts := Elab.async.set {} false
  let (env, msgs) ← processHeader header opts msgs ctx (mainModule := `Main)
  if msgs.hasErrors then throw (IO.userError "header")
  let init := { Command.mkState env msgs opts with infoState.enabled := true }
  let mut state : Frontend.State := {commandState := init, parserState := ps, cmdPos := ps.pos}
  repeat
    let (done, next) ← (Frontend.processCommand.run {inputCtx := ctx}).run state
    let cs := next.commandState
    let orig := next.commands.back!
    if let some r := orig.getRange? then
      if r.stop.byteIdx == src.utf8ByteSize then
        unless cs.messages.hasErrors do throw (IO.userError "unexpected success")
        let errors := cs.messages.toList.filter (·.severity == .error)
        unless errors.length == 1 do throw (IO.userError "error count")
        unless (← errors.head!.data.toString).startsWith "unsolved goals" do
          throw (IO.userError "unexpected error")
        for tree in cs.infoState.substituteLazy.get.trees do
          emitInitial tree preludeText.utf8ByteSize src.utf8ByteSize
        IO.println "D2_UNSOLVED"
        return
    if cs.messages.hasErrors || done then throw (IO.userError "command")
    state := next
