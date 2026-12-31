import Lean
open Lean Lean.Elab

-- Serialize a closed type, retaining De Bruijn indices, constants, binder
-- visibility and universes. Binder names and source metadata are immaterial.
private def nm : Name → Json
  | .anonymous => Json.null
  | .str p s => .arr #[nm p, toJson s]
  | .num p n => .arr #[nm p, toJson n]

private def lev : Level → Json
  | .zero => toJson "zero"
  | .succ a => .arr #[toJson "s", lev a]
  | .max a b => .arr #[toJson "max", lev a, lev b]
  | .imax a b => .arr #[toJson "imax", lev a, lev b]
  | .param p => .arr #[toJson "p", nm p]
  | .mvar _ => panic! "open level"


private structure Graph where
  memo : ExprStructMap Nat := {}
  nodes : Array Json := #[]

private partial def intern (e : Expr) : StateM Graph Json := do
  if let some i := (← get).memo.get? e then return toJson i
  let item ← match e with
    | .bvar i => pure (Json.arr #[toJson "b", toJson i])
    | .sort l => pure (.arr #[toJson "sort", lev l])
    | .const n ls => pure (.arr #[toJson "const", nm n, .arr ((ls.map lev).toArray)])
    | .app f x => pure (.arr #[toJson "app", ← intern f, ← intern x])
    | .lam _ t b k => pure (.arr #[toJson "lam", toJson (reprStr k), ← intern t, ← intern b])
    | .forallE _ t b k => pure (.arr #[toJson "forall", toJson (reprStr k), ← intern t, ← intern b])
    | .letE _ t v b d => pure (.arr #[toJson "let", ← intern t, ← intern v, ← intern b, toJson d])
    | .lit (.natVal n) => pure (.arr #[toJson "n", toJson n])
    | .lit (.strVal s) => pure (.arr #[toJson "str", toJson s])
    | .mdata _ t => return ← intern t
    | .proj n i t => pure (.arr #[toJson "proj", nm n, toJson i, ← intern t])
    | _ => panic! "open expression"
  let i := (← get).nodes.size
  modify fun s => { memo := s.memo.insert e i, nodes := s.nodes.push item }
  return toJson i

-- No theorem values, tactics, traces, imports from source or generated code.
def main : IO Unit := do
  initSearchPath (← findSysroot)
  let paths := (← IO.FS.lines "modules").toList
  let modules := Std.HashSet.ofList paths
  let env ← importModules #[{module := `Mathlib}] {}
  let all := env.header.moduleNames
  let mut seen := 0
  for n in all do
    if modules.contains n.toString then seen := seen + 1
  let mut count := 0
  let out ← IO.getStdout
  for (name, ci) in env.constants do
    let .thmInfo thm := ci | continue
    let some mid := env.getModuleIdxFor? name | continue
    unless modules.contains all[mid.toNat]!.toString do continue
    if thm.type.hasMVar || thm.type.hasFVar || thm.type.hasLooseBVars then
      throw (IO.userError "open type")
    let us := (List.range thm.levelParams.length).map (fun i => Level.param (.num .anonymous i))
    let ty := thm.type.instantiateLevelParams thm.levelParams us
    let (root, graph) := (intern ty).run {}
    let row := Json.arr #[toJson name.toString, .arr #[toJson us.length, root, .arr graph.nodes]]
    out.putStrLn row.compress
    count := count + 1
  out.putStrLn (Json.arr #[toJson count, toJson seen, toJson modules.size]).compress
