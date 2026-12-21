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

private partial def typ : Expr → Json
  | .bvar i => .arr #[toJson "b", toJson i]
  | .sort l => .arr #[toJson "sort", lev l]
  | .const n ls => .arr #[toJson "const", nm n, .arr ((ls.map lev).toArray)]
  | .app f x => .arr #[toJson "app", typ f, typ x]
  | .lam _ t b k => .arr #[toJson "lam", toJson (reprStr k), typ t, typ b]
  | .forallE _ t b k => .arr #[toJson "forall", toJson (reprStr k), typ t, typ b]
  | .letE _ t v b d => .arr #[toJson "let", typ t, typ v, typ b, toJson d]
  | .lit (.natVal n) => .arr #[toJson "n", toJson n]
  | .lit (.strVal s) => .arr #[toJson "str", toJson s]
  | .mdata _ e => typ e
  | .proj n i e => .arr #[toJson "proj", nm n, toJson i, typ e]
  | _ => panic! "open expression"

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
    let row := Json.arr #[toJson name.toString, .arr #[toJson us.length, typ ty]]
    out.putStrLn row.compress
    count := count + 1
  out.putStrLn (Json.arr #[toJson count, toJson seen, toJson modules.size]).compress
