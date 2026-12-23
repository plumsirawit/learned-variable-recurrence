import Lean
open Lean Elab Meta

private abbrev Query := String × Nat × Nat
private abbrev Hit := ContextInfo × TacticInfo × MetavarContext

private def rendered (gs : List MVarId) : MetaM String := do
  let rows ← gs.mapM fun g => do return (← ppGoal g).pretty
  return String.intercalate "\n\n" rows

private partial def collect (lo hi : Nat) (tree : InfoTree) (ctx? : Option ContextInfo := none)
    (top : Option MetavarContext := none) : Array Hit := Id.run do
  match tree with
  | .context c t => return collect lo hi t (c.mergeIntoOuter? ctx?) top
  | .node info nodes =>
    let mut hits := #[]
    let mut finalCtx := top
    if let .ofTacticInfo t := info then
      if finalCtx.isNone then finalCtx := some t.mctxAfter
      if let .original .. := t.stx.getHeadInfo then
        if let some span := t.stx.getRange? then
          if let .node _ kind _ := t.stx then
            let wrapper := [`null, ``cdot, ``cdotTk, ``Lean.Parser.Term.byTactic,
              ``Lean.Parser.Tactic.tacticSeq, ``Lean.Parser.Tactic.tacticSeq1Indented,
              ``Lean.Parser.Tactic.«tactic_<;>_», ``Lean.Parser.Tactic.paren].contains kind
            if !wrapper && span.start.byteIdx == lo && span.stop.byteIdx == hi then
              if let some ctx := ctx? then hits := hits.push (ctx,t,finalCtx.getD t.mctxAfter)
    for child in nodes do hits := hits ++ collect lo hi child ctx? finalCtx
    return hits
  | _ => return #[]

private def checkChain (src path : String) (queries : Array Query) : IO String := do
  let input := Parser.mkInputContext src path
  let (header, parser, messages) ← Parser.parseHeader input
  let opts := Elab.async.set {} false
  let mainMod := ((path.dropEnd 5).toString.replace "/" ".").toName
  let (env, msgs) ← processHeader header opts messages input (mainModule := mainMod)
  let state ← IO.processCommands input parser (Command.mkState env msgs opts)
  if state.commandState.messages.hasErrors then return "prefix_error"
  let mut firstHit : Option Hit := none
  let mut prior : Option (List MVarId × String) := none
  let mut steps := #[]
  for (goals,lo,hi) in queries do
    let mut hits := #[]
    for tree in state.commandState.infoState.trees do
      hits := hits ++ collect lo hi tree
    let [(ctx,t,outer)] := hits.toList | return "node"
    if firstHit.isNone then firstHit := some (ctx,t,outer)
    let before := {ctx with mctx := t.mctxBefore}
    let after := {ctx with mctx := t.mctxAfter}
    let pre ← before.runMetaM {} (rendered t.goalsBefore)
    if pre != goals || t.goalsBefore.isEmpty then return "trace"
    if let some (ids,view) := prior then
      if ids != t.goalsBefore || view != pre then return "continuation"
    let post ← after.runMetaM {} (rendered t.goalsAfter)
    prior := some (t.goalsAfter,post)
    let text := (String.Pos.Raw.mk lo).extract src (String.Pos.Raw.mk hi)
    let .ok stx := Parser.runParserCategory ctx.env `tactic text | return "parse"
    steps := steps.push (pre,stx,post,t.goalsBefore.length,t.goalsAfter.length)
  let some (ctx,t,outer) := firstHit | return "node"
  let some ([],_) := prior | return "recorded_open"
  let [g] := t.goalsBefore | return "unsupported"
  let start := {ctx with mctx := t.mctxBefore, ngen := ctx.ngen.mkChild.1}
  let failure ← IO.mkRef "error"
  try
    start.runMetaM {} do
      let run : TermElabM (List MVarId) := Term.withoutErrToSorry <| Term.withSynthesize do
        Tactic.run g <| Tactic.withoutRecover do
          for (pre,stx,post,n,m) in steps do
            let incoming ← Tactic.getUnsolvedGoals
            if incoming.length != n || (← rendered incoming) != pre then
              failure.set "replay_pre"
              throwError "pre"
            Tactic.evalTactic stx
            let outgoing ← Tactic.getUnsolvedGoals
            if outgoing.length != m || (← rendered outgoing) != post then
              failure.set "replay_post"
              throwError "post"
      let remaining ← run.run'
      if (← Core.getMessageLog).hasErrors then return "error"
      if !remaining.isEmpty then return "open"
      let val ← instantiateMVars (mkMVar g)
      let observed ← withMCtx outer <| instantiateMVars (mkMVar g)
      if val.hasSorry || val.hasMVar || observed.hasSorry || observed.hasMVar then return "incomplete"
      if val != observed then return "expression_differs"
      return "match"
  catch _ => failure.get

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let j ← IO.ofExcept (Json.parse (← (← IO.getStdin).getLine))
  let (src,path,queries) ← IO.ofExcept (fromJson? (α := String × String × Array Query) j)
  IO.println (← checkChain src path queries)
