import Lean
open Lean Elab Meta

-- Synthetic inputs only. Compare single-goal closers, never infer success from goal counts.
private def testStep (ctx : ContextInfo) (t : TacticInfo) (outer : MetavarContext)
    (text : String) : IO String := do
  let [g] := t.goalsBefore | return "unsupported"
  let .ok stx := Parser.runParserCategory ctx.env `tactic text | return "parse"
  let before := { ctx with mctx := t.mctxBefore, ngen := ctx.ngen.mkChild.1 }
  try
    before.runMetaM {} do
      let run : TermElabM (List MVarId) := Term.withoutErrToSorry <| Term.withSynthesize do
        Tactic.run g <| Tactic.withoutRecover do
          Tactic.evalTactic stx
          Tactic.pruneSolvedGoals
      let after ← run.run'
      if (← Core.getMessageLog).hasErrors then return "error"
      if !after.isEmpty then return "open"
      let val ← instantiateMVars (mkMVar g)
      if val.hasSorry || val.hasMVar then return "incomplete"
      if !t.goalsAfter.isEmpty then return "mismatch"
      let observed ← withMCtx t.mctxAfter <| instantiateMVars (mkMVar g)
      if val != observed then return "mismatch"
      let committed ← withMCtx outer <| instantiateMVars (mkMVar g)
      if val != committed then return "different"
      return "match"
  catch _ => return "error"

private partial def visit (src : String) (tree : InfoTree) (ctx? : Option ContextInfo := none) (top : Option MetavarContext := none) : IO (Array (String × String)) := do
  match tree with
  | .context c t => visit src t (c.mergeIntoOuter? ctx?) top
  | .node info nodes =>
    let mut rows := #[]
    let mut finalCtx := top
    if let .ofTacticInfo t := info then
      if finalCtx.isNone then finalCtx := some t.mctxAfter
      if let .original .. := t.stx.getHeadInfo then
        if let some span := t.stx.getRange? then
          if let .node _ kind _ := t.stx then
            let text := span.start.extract src span.stop
            let wrapper := [`null, ``cdot, ``cdotTk,
              ``Lean.Parser.Term.byTactic, ``Lean.Parser.Tactic.tacticSeq,
              ``Lean.Parser.Tactic.tacticSeq1Indented, ``Lean.Parser.Tactic.«tactic_<;>_»,
              ``Lean.Parser.Tactic.paren].contains kind
            if ctx?.isSome && !wrapper && ["exact 0", "exact True.intro", "skip", "fail", "exact h", "constructor"].contains text then
              if let some ctx := ctx? then
                rows := rows.push (text, ← testStep ctx t (finalCtx.getD t.mctxAfter) text)
    for child in nodes do
      rows := rows ++ (← visit src child ctx? finalCtx)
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
    "example (h : True) : True := by first | (exact h; fail) | exact True.intro",
    "example (h : True) : True := by first | (exact h; fail) | exact h",
    "example : True ∧ True := by\n  constructor\n  exact True.intro\n  exact True.intro",
    "example : True := by exact 0"] do
    let ctx := Parser.mkInputContext text "Synthetic.lean"
    let state ← IO.processCommands ctx {} (Command.mkState env {} {})
    let mut rows := #[]
    for tree in state.commandState.infoState.trees do
      rows := rows ++ (← visit text tree)
    IO.println (toJson (state.commandState.messages.hasErrors,rows)).compress
