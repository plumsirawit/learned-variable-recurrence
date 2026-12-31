import Lean

open Lean Lean.Elab

-- Trusted source only. Requests are exact end-byte offsets, never arbitrary Lean snippets.
def emitSteps (tree : InfoTree) (stop : Nat) (env : Environment) : IO Unit := do
  tree.visitM' (postNode := fun ci it _ => do
    let .ofTacticInfo t := it | return
    let some p := ci.parentDecl? | return
    let some (.thmInfo thm) := env.find? p | return
    if thm.value.hasSorry || thm.type.hasSorry || t.goalsBefore.isEmpty then return
    let some span := t.stx.getRange? (canonicalOnly := true) | return
    let before := { ci with mctx := t.mctxBefore }
    let after := { ci with mctx := t.mctxAfter }
    let b := (← before.ppGoals t.goalsBefore).pretty 120
    let a ← if t.goalsAfter.isEmpty then pure "" else do pure ((← after.ppGoals t.goalsAfter).pretty 120)
    let mut axioms := #[]
    if t.stx.getKind == ``Lean.Parser.Term.byTactic then
      let finalCtx := { ci with env := env }
      axioms ← finalCtx.runMetaM {} (collectAxioms p)
    let obj := Json.mkObj [
      ("axioms", toJson (axioms.map (·.toString))),
      ("name", toJson p.toString), ("stop", toJson stop),
      ("start", toJson span.start.byteIdx), ("end", toJson span.stop.byteIdx),
      ("kind", toJson t.stx.getKind.toString),
      ("before", toJson b), ("after", toJson a),
      ("in", toJson (t.goalsBefore.map (·.name.toString))),
      ("out", toJson (t.goalsAfter.map (·.name.toString)))]
    IO.println s!"D2_STEP {obj.compress}")

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let data ← (← IO.getStdin).readToEnd
  let [ends, source] := data.splitOn "\x00" | throw (IO.userError "frame")
  let ends := (ends.splitOn ",").map String.toNat!
  let ctx := Parser.mkInputContext source "Main.lean"
  let (header, ps, msgs) ← Parser.parseHeader ctx
  let opts := Elab.async.set {} false
  let (env, msgs) ← processHeader header opts msgs ctx (mainModule := `Main)
  if msgs.hasErrors then throw (IO.userError "header")
  let init := { Command.mkState env msgs opts with infoState.enabled := true }
  let mut state : Frontend.State := {commandState := init, parserState := ps, cmdPos := ps.pos}
  let mut n := 0
  repeat
    let (done, next) ← (Frontend.processCommand.run {inputCtx := ctx}).run state
    let cs := next.commandState
    if cs.messages.hasErrors then throw (IO.userError "command")
    let orig := next.commands.back!
    if let some r := orig.getRange? then
      if ends.contains r.stop.byteIdx then
        n := n+1
        for tree in cs.infoState.substituteLazy.get.trees do
          emitSteps tree r.stop.byteIdx cs.env
    state := next
    if done then break
  IO.println s!"D2_FINISH {n}"
