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

-- A single serializer for independent prefix and compiled-module checks.
private def describe (env : Environment) (name : Name) (spans : List Nat) : IO Unit := do
  let some (.defnInfo d) := env.find? name | return
  if name.toString.startsWith "_private" || d.safety != .safe then return
  for e in [d.type, d.value] do
    if e.hasSorry || e.hasMVar || e.hasFVar || e.hasLooseBVars ||
        e.getUsedConstants.contains name then return
  let ax ← (collectAxioms name : CoreM _).toIO' {fileName := "Check.lean",fileMap := default} {env}
  let us := (List.range d.levelParams.length).map (fun i => Level.param (.num .anonymous i))
  let close := fun (e : Expr) => Json.arr #[toJson us.length, typ (e.instantiateLevelParams d.levelParams us)]
  let row := Json.arr #[toJson name.toString, toJson spans, close d.type, close d.value,
    toJson (ax.map (·.toString))]
  IO.println ("DEFINED " ++ row.compress)

private def record (cmd : Syntax) (prev env : Environment) (name : Name) : IO Unit := do
  if prev.contains name || cmd.getKind != ``Parser.Command.declaration then return
  let d := cmd[1]
  unless d.getKind == ``Parser.Command.definition || d.getKind == ``Parser.Command.«abbrev» do return
  unless d[1][0].isIdent && d[3].getKind == ``Parser.Command.declValSimple &&
         d[3][0].isAtom && d[3][0].getAtomVal == ":=" &&
         d[3][1].getTailPos? == cmd.getTailPos? do return
  let some c := cmd.getRange? | return
  let some n := d[1][0].getRange? | return
  let some a := d[3][0].getRange? | return
  describe env name [c.start.byteIdx,n.start.byteIdx,n.stop.byteIdx,a.start.byteIdx,a.stop.byteIdx,c.stop.byteIdx]

private unsafe def owner (moduleName : String) : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let m := moduleName.toName
  let env ← importModules #[{module := m}] {} (loadExts := true)
  let imports := env.header.moduleNames
  IO.println ("IMPORTS " ++ (toJson (imports.map (·.toString))).compress)
  for raw in (← (← IO.getStdin).readToEnd).splitOn "\n" do
    let name := raw.toName
    let some idx := env.getModuleIdxFor? name | continue
    if imports[idx.toNat]? == some m then describe env name []
  IO.println "COMPLETE"

unsafe def main (args : List String) : IO Unit := do
  if let ["owner", moduleName] := args then return ← owner moduleName
  let ["source", moduleName] := args | throw (IO.userError "mode")
  let file := moduleName.replace "." "/" ++ ".lean"
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let [request,src] := (← (← IO.getStdin).readToEnd).splitOn "\x00" | throw (IO.userError "frame")
  let mut wanted : Std.HashMap Nat Name := {}
  for line in request.splitOn "\n" do
    let [stop,name] := line.splitOn " " | throw (IO.userError "binding")
    wanted := wanted.insert stop.toNat! name.toName
  let ctx := Parser.mkInputContext src file
  let (header, ps, msgs) ← Parser.parseHeader ctx
  let opts := Elab.async.set {} false
  let (env, log) ← processHeader header opts msgs ctx (leakEnv := true) (mainModule := moduleName.toName)
  if log.hasErrors then throw (IO.userError "header")
  let mut state : Frontend.State := {commandState := Command.mkState env log opts, parserState := ps, cmdPos := ps.pos}
  repeat
    let (done,next) ← (Frontend.processCommand.run {inputCtx := ctx}).run state
    if next.commandState.messages.hasErrors then throw (IO.userError "command")
    if let some cmd := next.commands.back? then
      if let some p := cmd.getTailPos? then
        if let some n := wanted[p.byteIdx]? then
          record cmd state.commandState.env next.commandState.env n
    state := next
    if done then break
  IO.println "COMPLETE"
