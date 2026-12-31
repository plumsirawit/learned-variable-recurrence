-- Diagnostic only. The caller must certify a proof in an unmodified prefix.
module
public meta import Lean
public meta section

namespace TrackD
open Lean Meta Elab Tactic

private def act (text : String) : TacticM Unit := do
  let .ok tac := Parser.runParserCategory (← getEnv) `tactic text
    | throwError "bad action"
  withoutRecover <| evalTactic tac
  pruneSolvedGoals

private def branch (roots : List MVarId) (tac finish : String) : TacticM (String × String) := do
  act tac
  act finish
  for g in roots do
    if (← instantiateMVars (mkMVar g)).hasSorry then
      return ("admission", "")
  let after ← getUnsolvedGoals
  if after.isEmpty then return ("closed", "")
  let text ← after.mapM fun g => do return (← ppGoal g).pretty
  return ("open", String.intercalate "\n\n" text)

elab "trackDBranch " data:str : tactic => do
  let .ok raw := Json.parse data.getString | throwError "invalid input"
  let .ok (finish, items) := fromJson? (α := String × Array String) raw | throwError "bad slate"
  let roots ← getUnsolvedGoals
  let mut rows : Array Json := #[]
  for tac in items do
    let saved ← Tactic.saveState
    let start ← IO.monoNanosNow
    let (result, hb) ← withHeartbeats <| Core.withCurrHeartbeats <|
      tryCatchRuntimeEx (branch roots tac finish)
        (fun e => pure (if e matches .internal .. then "internal" else "error", ""))
    let elapsed := (← IO.monoNanosNow) - start
    saved.restore true
    rows := rows.push (Json.mkObj [("status", toJson result.1), ("goal", toJson result.2),
      ("ns", toJson elapsed), ("heartbeats", toJson hb)])
  IO.println s!"TRACK_D_BRANCH {toJson rows |>.compress}"
  throwError "Track D branching finished"

end TrackD
