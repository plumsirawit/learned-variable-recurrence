-- C08. Insert before the original tactic block. Do not change the original goal.
module
public meta import Lean
public meta section
open Lean Meta Elab

namespace TrackCProbe

-- Recursive declaration placeholders must never be abstracted as hypotheses.
def binders : MetaM (Array Expr) := do
  let mut vars := #[]
  for d in ← getLCtx do
    unless d.isImplementationDetail || d.isAuxDecl do vars := vars.push d.toExpr
  return vars

partial def fingerprint : Expr → UInt64
  | .app a b => mixHash 1 (mixHash (fingerprint a) (fingerprint b))
  | .forallE _ a b _ => mixHash 2 (mixHash (fingerprint a) (fingerprint b))
  | .lam _ a b _ => mixHash 3 (mixHash (fingerprint a) (fingerprint b))
  | .letE _ a b c _ => mixHash 4 (mixHash (fingerprint a) (mixHash (fingerprint b) (fingerprint c)))
  | .proj n i a => mixHash (hash (n,i)) (fingerprint a)
  | .mdata _ a => fingerprint a
  | .const n _ => mixHash 5 (hash n)
  | .sort _ => 6
  | e => mixHash 7 (hash e)

def attrs (g : MVarId) : MetaM (Array String × Expr) := g.withContext do
  let t ← instantiateMVars (← g.getType)
  let mut xs := #[]
  let mut num := 0
  for d in ← getLCtx do
    if d.isImplementationDetail || d.isAuxDecl then continue
    num := num + 1
    xs := xs ++ (← instantiateMVars d.type).getUsedConstants.map ("h:" ++ toString ·)
  xs := xs ++ t.getUsedConstants.map ("t:" ++ toString ·)
  let ty ← mkForallFVars (← binders) t
  return (xs.push s!"d:{t.approxDepth.toNat / 3}" |>.push s!"n:{num}",ty)

-- Kernel checks in the pre-attempt environment. Inline new proof helpers.
def expandProof (env current : Environment) (p : Expr) (fuel : Nat) : Expr :=
  match fuel with
  | 0 => p
  | fuel+1 => p.replace fun e => do
    let .const n us := e | none
    if env.contains n then none else
      let info ← current.find? n
      let body ← info.value? (allowOpaque := true)
      some (expandProof env current (body.instantiateLevelParams info.levelParams us) fuel)

def test (g : MVarId) (ty : Expr) (tac : Syntax) : TermElabM String := g.withContext do
  let env ← getEnv
  let gs ← Tactic.run g (Tactic.withoutRecover <| Tactic.evalTactic tac)
  if !gs.isEmpty then return "partial"
  let ans ← instantiateMVars (mkMVar g)
  let p := expandProof env (← getEnv) (← mkLambdaFVars (← binders) ans) 32
  if p.hasSorry || p.hasMVar || p.hasFVar || ty.hasMVar || ty.hasFVar || ty.hasSorry then return "open"
  let us := (collectLevelParams (collectLevelParams {} ty) p).params.toList
  let d := Declaration.thmDecl {name := `TrackCChecked, type := ty, levelParams := us, value := p}
  match env.addDeclCore 20000000 2048 d none with
  | .ok _ => return "ok"
  | .error _ => return "kernel"

def inspectGoal (g : MVarId) (key : Nat) : TermElabM Unit := do
  let (x,ty) ← attrs g
  let tacs : Array Syntax := #[← `(tactic| rfl), ← `(tactic| assumption),
    ← `(tactic| contradiction), ← `(tactic| omega), ← `(tactic| grind only),
    ← `(tactic| simp_all only), ← `(tactic| solve_by_elim only),
    ← `(tactic| simp only [*, true_and, and_true, false_or, or_false, not_false_eq_true,
      if_true, if_false, Nat.add_zero, Nat.zero_add, Nat.mul_one, Nat.one_mul, List.append_nil]),
    ← `(tactic| grind)]
  let mut actions := #[]
  for tac in tacs do
    let st ← Term.saveState
    let start ← IO.monoNanosNow
    let (status,hb) ← withHeartbeats <| Core.withCurrHeartbeats <|
      withTheReader Core.Context (fun c => {c with maxHeartbeats := 5000000}) <|
      tryCatchRuntimeEx (test g ty tac)
        (fun e => pure (if e matches .internal .. then "internal" else "error"))
    let elapsed := (← IO.monoNanosNow) - start
    st.restore true
    actions := actions.push (toJson #[toJson status,toJson hb,toJson elapsed])
  let decl ← Term.getDeclName?
  let row := Json.mkObj [("line",toJson key),("name",toJson (toString decl)),
      ("x",toJson x),("type",toJson (fingerprint ty)),("actions",toJson actions)]
  IO.println s!"PROBE {row.compress}"

elab "trackCProbe " key:num : tactic => do
  let g ← Tactic.getMainGoal
  let _ ← liftM (inspectGoal g key.getNat)
end TrackCProbe
