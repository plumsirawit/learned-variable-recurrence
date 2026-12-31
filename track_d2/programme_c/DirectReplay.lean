import Lean
open Lean Elab Meta

-- Diagnostic of pinned ordinary prefixes only. Compare single-goal closers, never infer success from goal counts.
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

private partial def inspectStep (src goals : String) (lo hi : Nat) (tree : InfoTree)
    (ctx? : Option ContextInfo := none) (top : Option MetavarContext := none) :
    IO (Array String) := do
  match tree with
  | .context c t => inspectStep src goals lo hi t (c.mergeIntoOuter? ctx?) top
  | .node info nodes =>
    let mut rows := #[]
    let mut finalCtx := top
    if let .ofTacticInfo t := info then
      if finalCtx.isNone then finalCtx := some t.mctxAfter
      if let .original .. := t.stx.getHeadInfo then
        if let some span := t.stx.getRange? then
          if let .node _ kind _ := t.stx then
            let wrapper := [`null, ``cdot, ``cdotTk,
              ``Lean.Parser.Term.byTactic, ``Lean.Parser.Tactic.tacticSeq,
              ``Lean.Parser.Tactic.tacticSeq1Indented, ``Lean.Parser.Tactic.«tactic_<;>_»,
              ``Lean.Parser.Tactic.paren].contains kind
            if !wrapper && span.start.byteIdx == lo && span.stop.byteIdx == hi then
              if let some ctx := ctx? then
                let before := { ctx with mctx := t.mctxBefore }
                let view ← before.runMetaM {} do
                  let rendered ← t.goalsBefore.mapM fun g => do
                    return (← Meta.ppGoal g).pretty
                  return String.intercalate "\n\n" rendered
                if view == goals then
                  let text := span.start.extract src span.stop
                  rows := rows.push (← testStep ctx t (finalCtx.getD t.mctxAfter) text)
                else
                  rows := rows.push "goal"
    for child in nodes do
      rows := rows ++ (← inspectStep src goals lo hi child ctx? finalCtx)
    return rows
  | _ => return #[]

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let line ← (← IO.getStdin).getLine
  let j ← IO.ofExcept (Json.parse line)
  let (src, path, goals, lo, hi) ← IO.ofExcept (fromJson? (α := String × String × String × Nat × Nat) j)
  let input := Parser.mkInputContext src path
  let (header, parser, messages) ← Parser.parseHeader input
  let opts := Elab.async.set {} false
  let mainMod := ((path.dropEnd 5).toString.replace "/" ".").toName
  let (env, msgs) ← processHeader header opts messages input (mainModule := mainMod)
  let state ← IO.processCommands input parser (Command.mkState env msgs opts)
  if state.commandState.messages.hasErrors then
    IO.println "prefix_error"
    return
  let mut results := #[]
  for tree in state.commandState.infoState.trees do
    results := results ++ (← inspectStep src goals lo hi tree)
  match results.toList with
  | [] => IO.println "missing"
  | [one] => IO.println one
  | _ => IO.println "ambiguous"
