import Lean.Elab.Frontend
import Lean.Util.CollectAxioms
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

-- Inspect the locally rebuilt environment. Emit only module names, types and axioms.
unsafe def main (args : List String) : IO Unit := do
  let [moduleName] := args | throw (IO.userError "module")
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules #[{module := moduleName.toName}] {} (loadExts := true)
  let names := env.header.moduleNames
  IO.println ("IMPORTS " ++ (toJson (names.map (·.toString))).compress)
  for raw in (← (← IO.getStdin).readToEnd).splitOn "\n" do
    let name := raw.toName
    let some idx := env.getModuleIdxFor? name | continue
    let some owner := names[idx.toNat]? | continue
    if owner != moduleName.toName then continue
    let some (.thmInfo thm) := env.find? name | continue
    if thm.type.hasSorry || thm.type.hasMVar || thm.type.hasFVar ||
        thm.type.hasLooseBVars then continue
    let axioms ← (collectAxioms name : CoreM _).toIO' {fileName := "Owner.lean",fileMap := default} {env}
    let us := (List.range thm.levelParams.length).map (fun i => Level.param (.num .anonymous i))
    let ty := thm.type.instantiateLevelParams thm.levelParams us
    let row := Json.arr #[toJson name.toString, toJson owner.toString,
      .arr #[toJson us.length,typ ty], toJson (axioms.map (·.toString))]
    IO.println ("OWNER " ++ row.compress)
  IO.println "COMPLETE"
