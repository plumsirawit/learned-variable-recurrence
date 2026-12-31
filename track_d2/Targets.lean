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

def inspectTarget (stop : Nat) (target : String) (prev env : Environment) : IO Unit := do
  let names := env.checked.get.constants.foldStage2 (fun (acc : Array Name) n _ =>
    if !prev.contains n && (n.toString == target || n.toString.endsWith ("." ++ target)) then
      acc.push n else acc) #[]
  unless names.size == 1 do return
  let p := names[0]!
  let some (.thmInfo thm) := env.find? p | return
  if thm.value.hasSorry || thm.type.hasSorry || thm.type.hasMVar ||
      thm.type.hasFVar || thm.type.hasLooseBVars then return
  let ax ← (collectAxioms p : CoreM _).toIO' { fileName := "Main.lean", fileMap := default } { env }
  let mut deps := #[]
  let used := thm.type.getUsedConstantsAsSet
  for dep in thm.value.getUsedConstants do
    if dep.isInternal || used.contains dep then continue
    let some (.thmInfo _) := prev.find? dep | continue
    let owner := (prev.getModuleIdxFor? dep).map (fun i => prev.header.moduleNames[i.toNat]!.toString)
    deps := deps.push (Json.arr #[toJson dep.toString, toJson owner])
  let us := (List.range thm.levelParams.length).map (fun i => Level.param (.num .anonymous i))
  let ty := thm.type.instantiateLevelParams thm.levelParams us
  let obj := Json.mkObj [("stop",toJson stop),("name",toJson p.toString),
    ("type",Json.arr #[toJson us.length, typ ty]),("axioms",toJson (ax.map (·.toString))),
    ("prior",Json.arr deps)]
  IO.println s!"D2_TARGET {obj.compress}"

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let [queries, source] := (← (← IO.getStdin).readToEnd).splitOn "\x00"
    | throw (IO.userError "frame")
  let mut wanted : Std.HashMap Nat String := {}
  for row in queries.splitOn "\n" do
    let [stop, name] := row.splitOn " " | throw (IO.userError "request")
    wanted := wanted.insert stop.toNat! name
  let ctx := Parser.mkInputContext source "Main.lean"
  let (header, ps, msgs) ← Parser.parseHeader ctx
  let opts := Elab.async.set {} false
  let (env, msgs) ← processHeader header opts msgs ctx (mainModule := `Main)
  if msgs.hasErrors then throw (IO.userError "header")
  let mut state : Frontend.State := {commandState := Command.mkState env msgs opts, parserState := ps, cmdPos := ps.pos}
  repeat
    let (done, next) ← (Frontend.processCommand.run {inputCtx := ctx}).run state
    let cs := next.commandState
    if cs.messages.hasErrors then throw (IO.userError "command")
    if let some r := next.commands.back!.getRange? then
      if let some name := wanted[r.stop.byteIdx]? then
        inspectTarget r.stop.byteIdx name state.commandState.env cs.env
    state := next
    if done then break
  IO.println "D2_COMPLETE"
