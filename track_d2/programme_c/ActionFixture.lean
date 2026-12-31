import Lean
open Lean Elab Meta

-- Fixed synthetic inputs only. Count the original syntax nodes of interest.
private partial def visit (src : String) (tree : InfoTree) (ctx? : Option ContextInfo := none) : Array (String × Nat × Nat) := Id.run do
  match tree with
  | .context c t => return visit src t (c.mergeIntoOuter? ctx?)
  | .node info nodes =>
    let mut rows := #[]
    if let .ofTacticInfo t := info then
      if let .original .. := t.stx.getHeadInfo then
        if let some span := t.stx.getRange? then
          if let .node _ kind _ := t.stx then
            let text := span.start.extract src span.stop
            let wrapper := [`null, ``cdot, ``cdotTk,
              ``Lean.Parser.Term.byTactic, ``Lean.Parser.Tactic.tacticSeq,
              ``Lean.Parser.Tactic.tacticSeq1Indented, ``Lean.Parser.Tactic.«tactic_<;>_»,
              ``Lean.Parser.Tactic.paren].contains kind
            if ctx?.isSome && !wrapper && ["exact 0", "exact True.intro", "skip", "fail", "exact h"].contains text then
              rows := rows.push (text,t.goalsBefore.length,t.goalsAfter.length)
    for child in nodes do
      rows := rows ++ visit src child ctx?
    return rows
  | _ => return #[]

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules #[{module := `Lean}] {} (loadExts := true)
  for text in [
    "example : True := by exact True.intro",
    "example : True := by skip; exact True.intro",
    "example : True := by first | exact 0 | exact True.intro",
    "example : True := by\n  fail_if_success exact 0\n  exact True.intro",
    "example : True := by\n  try fail\n  exact True.intro",
    "example (h : True) : True := by exact h",
    "example : True := by exact 0"] do
    let ctx := Parser.mkInputContext text "Synthetic.lean"
    let state ← IO.processCommands ctx {} (Command.mkState env {} {})
    let mut rows := #[]
    for tree in state.commandState.infoState.trees do
      rows := rows ++ visit text tree
    IO.println (toJson (state.commandState.messages.hasErrors,rows)).compress
