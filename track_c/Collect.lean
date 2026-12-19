import Lean
import Std
open Lean Meta Elab

namespace TrackC

-- Kernel checks a fresh theorem in the *original* environment. Do not trust
-- tactic success, or let a tactic's newly added declarations survive.
partial def safeDeps (env : Environment) (target : Name) (idx : ModuleIdx)
    (todo : List Name) (seen : NameSet := {}) : Bool := Id.run do
  let n :: ns := todo | return true
  if n == target || n == ``sorryAx then return false
  if seen.contains n then return safeDeps env target idx ns seen
  let some i := env.getModuleIdxFor? n | return false
  -- Modules precede their dependents. Earlier modules cannot depend on target.
  if i.toNat < idx.toNat then return safeDeps env target idx ns seen
  let some c := env.find? n | return false
  return safeDeps env target idx (c.getUsedConstantsAsSet.toList ++ ns) (seen.insert n)

-- Some tactics synthesize private helper theorems. Inline only new constants
-- with bodies. Check the resulting closed proof in the original environment.
-- Missing, recursive or axiom-only helpers still fail closed.
def inlineAux (env current : Environment) (p : Expr) (fuel : Nat) : Expr :=
  match fuel with
  | 0 => p
  | fuel+1 => p.replace fun e => do
    let .const n us := e | none
    if env.contains n then none else
      let info ← current.find? n
      let body ← info.value? (allowOpaque := true)
      let instantiated := body.instantiateLevelParams info.levelParams us
      some (inlineAux env current instantiated fuel)

def validate (env : Environment) (v : TheoremVal) (idx : ModuleIdx)
    (root : Expr) : TermElabM String := do
  let p := inlineAux env (← getEnv) (← instantiateMVars root) 32
  if p.hasMVar || p.hasSorry || p.hasFVar then return "open"
  if !safeDeps env v.name idx p.getUsedConstants.toList then return "deps"
  let d := Declaration.thmDecl { name := `TrackCCandidate, type := v.type, levelParams := v.levelParams, value := p }
  match env.addDeclCore 20000000 2048 d none with
  | .ok _ => return "ok"
  | .error _ => return "kernel"

def features (g : MVarId) : MetaM Json := g.withContext do
  let t ← instantiateMVars (← g.getType)
  let mut xs := #[]
  let mut num := 0
  for d in ← getLCtx do
    if d.isImplementationDetail then continue
    num := num + 1
    xs := xs ++ (← instantiateMVars d.type).getUsedConstants.map ("h:" ++ toString ·)
  xs := xs ++ t.getUsedConstants.map ("t:" ++ toString ·)
  return toJson (xs.push s!"d:{t.approxDepth.toNat / 3}" |>.push s!"n:{num}")

def attempt (env : Environment) (v : TheoremVal) (idx : ModuleIdx) (root : Expr)
    (g : MVarId) (tac : Syntax) : TermElabM (String × Option MVarId) := do
  tryCatchRuntimeEx (do
    let gs ← Tactic.run g (Tactic.evalTactic tac)
    match gs with
    | [] => return (← validate env v idx root, none)
    | [a] => return ("partial", some a)
    | _ => return ("multi", none))
    (fun ex => pure (if ex matches .internal ..  then "internal" else "error", none))

def timed (env : Environment) (v : TheoremVal) (idx : ModuleIdx) (root : Expr)
    (g : MVarId) (tac : Syntax) : TermElabM (Json × Option MVarId) := do
  let t ← IO.monoNanosNow
  let ((status, next), hb) ← withHeartbeats <| Core.withCurrHeartbeats <|
    withTheReader Core.Context (fun c => {c with maxHeartbeats := 5000000}) <|
      attempt env v idx root g tac
  return (toJson #[toJson status, toJson hb, toJson ((← IO.monoNanosNow) - t)], next)

def menu (env : Environment) (v : TheoremVal) (idx : ModuleIdx) (root : Expr)
    (g : MVarId) (tacs : Array Syntax) : TermElabM (Array Json) := do
  let mut rows := #[]
  for tac in tacs do
    let st ← Term.saveState
    let (r, _) ← timed env v idx root g tac
    st.restore true
    rows := rows.push r
  return rows

-- Expr's built-in hash is deliberately coarse. Ignore binder names and annotations.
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

def collect (env : Environment) (v : TheoremVal) (idx : ModuleIdx) (mod : Name)
    (probe : Syntax) (tacs : Array Syntax) : TermElabM Unit := do
  let root ← mkFreshExprSyntheticOpaqueMVar v.type
  let (_, g) ← root.mvarId!.intros
  let x ← features g
  let reset ← Term.saveState
  let (p, g') ← timed env v idx root g probe
  let f ← g'.mapM (fun a => do pure (← features a))
  let k ← g'.mapM (fun h => menu env v idx root h tacs)
  reset.restore true
  let r ← menu env v idx root g tacs
  let recd := Json.mkObj [("module", toJson mod.toString), ("name", toJson v.name.toString),
    ("type", toJson (fingerprint v.type)), ("x", x), ("p", p), ("f", toJson f),
    ("k", toJson k), ("r", toJson r)]
  IO.println ("ROW " ++ recd.compress)

set_option maxHeartbeats 0 in
run_cmd Command.liftTermElabM do
  let env ← getEnv
  let mode := (← IO.getEnv "MODE").getD "smoke"
  let shard := ((← IO.getEnv "SHARD").getD "0").toNat!
  let shards := ((← IO.getEnv "SHARDS").getD "1").toNat!
  let probe ← `(tactic| simp only [*, true_and, and_true, false_or, or_false, not_false_eq_true,
    if_true, if_false, Nat.add_zero, Nat.zero_add, Nat.mul_one, Nat.one_mul, List.append_nil])
  let tacs : Array Syntax := #[← `(tactic| rfl), ← `(tactic| assumption),
    ← `(tactic| contradiction), ← `(tactic| omega), ← `(tactic| grind only),
    ← `(tactic| simp_all only), ← `(tactic| solve_by_elim only)]
  let mut todo := #[]
  for (name, ci) in env.constants do
    let .thmInfo v := ci | continue
    if name.isInternal || name.isImplementationDetail || isPrivateName name then continue
    let some idx := env.getModuleIdxFor? name | continue
    let mod := env.header.moduleNames[idx.toNat]!
    if !( (`Init.Data).isPrefixOf mod || (`Std.Data).isPrefixOf mod) then continue
    if mode == "smoke" && mod != `Init.Data.Nat.Div.Basic then continue
    if hash name % shards.toUInt64 != shard.toUInt64 then continue
    todo := todo.push (v, idx, mod)
  let mut count := 0
  for (v, idx, mod) in todo.qsort (fun a b => Name.lt a.1.name b.1.name) do
    if count % 100 == 0 then
      if (← System.FilePath.pathExists "STOP") || (← System.FilePath.pathExists "PAUSE") then return
      (← IO.getStdout).flush
    let st ← Term.saveState
    collect env v idx mod probe tacs
    st.restore true
    count := count + 1
    if mode == "smoke" && count >= 32 then break
  IO.println s!"DONE {count}"
end TrackC
