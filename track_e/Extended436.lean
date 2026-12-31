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

-- Replay only locally reconstructed, pinned source in its original module.
open Lean.Elab

-- Preserve original command scopes, including local notation.
private partial def theoremNode (s : Syntax) : Option Syntax := do
  if s.getKind == ``Parser.Command.«in» && s[2].getTailPos? == s.getTailPos? then
    return ← theoremNode s[2]
  let t := s[1]
  if s.getKind == Name.mkSimple "lemma" then
    guard (t[0].isAtom && t[0].getAtomVal == "lemma")
  else
    guard (s.getKind == ``Parser.Command.declaration && t.getKind == ``Parser.Command.theorem)
    guard (t[0].isAtom && t[0].getAtomVal == "theorem")
  guard (t[3].getKind == ``Parser.Command.declValSimple && t[3][0].isAtom &&
    t[3][0].getAtomVal == ":=" && t[3][1].getTailPos? == s.getTailPos?)
  return t

private def record (s : Syntax) (prev env : Environment) (name : Name) : IO Unit := do
  let some t := theoremNode s | return
  let some h := t.getRange? | return
  let some a := t[3][0].getRange? | return
  let some v := t[3][1].getRange? | return
  if prev.contains name then return
  let some (.thmInfo thm) := env.find? name | return
  if thm.value.hasSorry || thm.type.hasSorry || thm.type.hasMVar || thm.type.hasFVar ||
      thm.type.hasLooseBVars then return
  let axioms ← (collectAxioms name : CoreM _).toIO' {fileName := "Task.lean",fileMap := default} {env}
  let us := (List.range thm.levelParams.length).map (fun i => Level.param (.num .anonymous i))
  let ty := thm.type.instantiateLevelParams thm.levelParams us
  let spans := [h.start.byteIdx,a.start.byteIdx,a.stop.byteIdx,v.start.byteIdx,v.stop.byteIdx]
  let row := Json.arr #[toJson spans, toJson name.toString, .arr #[toJson us.length,typ ty],
    toJson (axioms.map (·.toString))]
  IO.println ("CHECKED " ++ row.compress)

unsafe def main (args : List String) : IO Unit := do
  let [moduleName] := args | throw (IO.userError "module")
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
