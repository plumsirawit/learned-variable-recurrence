-- Diagnostic only. Every proof claim must survive separate clean, uninstrumented replay.
module
public meta import Lean
public meta section

namespace TrackD
open Lean Meta Elab

private def goals (gs : List MVarId) : MetaM (List String) :=
  gs.mapM fun g => do
    return (← ppGoal g).pretty

private def applyOne (g : MVarId) (before : List String) (tac : Syntax) :
    TermElabM (String × Nat) := g.withContext do
  let pending ← Tactic.run g (Tactic.withoutRecover <| Tactic.evalTactic tac)
  if (← instantiateMVars (mkMVar g)).hasSorry then
    return ("admission", 0)
  if pending.isEmpty then
    return ("closed", 0)
  let after ← goals pending
  return (if before == after then "unchanged" else "changed", pending.length)

private def measure (g : MVarId) (items : Array (String × Bool)) : TermElabM Unit := do
  let before ← goals [g]
  let mut rows : Array Json := #[]
  for (text, safe) in items do
    let saved ← Term.saveState
    let start ← IO.monoNanosNow
    let (result, hb) ← withHeartbeats <| Core.withCurrHeartbeats <|
      tryCatchRuntimeEx (do
        match Parser.runParserCategory (← getEnv) `tactic text with
        | .error _ => pure ("parse_error", 0)
        | .ok parsed =>
          if safe then applyOne g before parsed else pure ("parsed_only", 0))
        (fun e => pure (if e matches .internal .. then "internal" else "error", 0))
    let elapsed := (← IO.monoNanosNow) - start
    saved.restore true
    rows := rows.push (Json.mkObj [("status", toJson result.1), ("goals", toJson result.2),
      ("ns", toJson elapsed), ("heartbeats", toJson hb)])
  IO.println s!"TRACK_D_RESULT {toJson rows |>.compress}"

elab "trackDProbe " data:str : tactic => do
  let .ok raw := Json.parse data.getString | throwError "invalid input"
  let .ok items := fromJson? (α := Array (String × Bool)) raw | throwError "bad slate"
  let g ← Tactic.getMainGoal
  let _ ← liftM (measure g items)
  throwError "Track D diagnostic finished"

end TrackD
