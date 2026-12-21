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

-- Candidate evidence only. Never elaborate incoming source or print proof bytes.
private def boundary (env : Environment) (raw : String) (cut : Nat) : IO Bool := do
  let ctx := Parser.mkInputContext raw "Candidate.lean"
  let (_, ps, msgs) ← Parser.parseHeader ctx
  let (cmd, _, log) := Parser.parseCommand ctx { env := env, options := {} } ps msgs
  if log.hasErrors || cmd.hasMissing then return false
  unless cmd.getKind == `lemma || (cmd.getKind == ``Lean.Parser.Command.declaration &&
      cmd[1].getKind == ``Lean.Parser.Command.«theorem») do return false
  let some full := cmd.getRange? | return false
  let some value := cmd[1].getArgs.back? | return false
  if value.getKind != ``Lean.Parser.Command.declValSimple then return false
  let some r := value[0].getRange? | return false
  return full.start.byteIdx == 0 && full.stop.byteIdx == raw.utf8ByteSize &&
    r.stop.byteIdx == cut && r.start.byteIdx + 2 == cut

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let init ← importModules #[{module := `Init}] {} (loadExts := true)
  enableInitializersExecution
  let std ← importModules #[{module := `Std}] {} (loadExts := true)
  enableInitializersExecution
  let bat ← importModules #[{module := `Batteries}] {} (loadExts := true)
  enableInitializersExecution
  let env ← importModules #[{module := `Mathlib}, {module := `Batteries}] {} (loadExts := true)
  let input ← IO.getStdin
  let out ← IO.getStdout
  repeat
    let line ← input.getLine
    if line == "" then break
    let .ok (.arr #[.str name,.str raw,cut]) := Json.parse line | throw (IO.userError "frame")
    let .ok n := cut.getNat? | throw (IO.userError "cut")
    let mut mask := 0
    for (weight, scope) in [(1,env), (2,init), (4,std), (8,bat)] do
      if ← boundary scope raw n then mask := mask + weight
    let mut result := Json.null
    if let some (.thmInfo thm) := env.find? name.toName then
      let us := (List.range thm.levelParams.length).map (fun i => Level.param (.num .anonymous i))
      let ty := thm.type.instantiateLevelParams thm.levelParams us
      result := Json.arr #[toJson us.length,typ ty]
    out.putStrLn (Json.arr #[toJson mask,result]).compress
    out.flush
