import Lean
open Lean

-- Answer-free fallback renderer for signatures containing nested byTactic
-- terms (Euler e4ed205): the outer value boundary is identified by declaration
-- syntax (declSig vs declVal via `signatures`), never by token search. Nested
-- byTactic bodies inside a signature are elided with an explicit, documented
-- marker token (\x01elided-tactic-body\x01, unlexable in Lean source) instead
-- of being projected; nothing is silently dropped and no proposition is
-- substituted. Validated on synthetic nested terms and on all previously
-- covered controls (rows must be byte-identical where no nested byTactic
-- exists).
private partial def leavesAF (stx : Syntax) : Array String := Id.run do
  match stx with
  | .node _ k xs =>
    if k == `Lean.Parser.Term.byTactic then
      return #["by", "\x01elided-tactic-body\x01"]
    return xs.flatMap leavesAF
  | .ident _ raw _ _ => return #[raw.toString]
  | .atom _ s => return #[s]
  | .missing => return #[""]

private partial def signatures (stx : Syntax) : Array Syntax := Id.run do
  if stx.getKind == ``Lean.Parser.Command.declSig then return #[stx]
  if stx.getKind == ``Lean.Parser.Command.declValSimple then return #[]
  return stx.getArgs.flatMap signatures

private def activateScopedAll (env : Environment) (ns : Name) : IO Environment := do
  let exts ← scopedEnvExtensionsRef.get
  let mut env := env
  for ext in exts do
    env := ext.activateScoped env ns
  return env

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env0 ← importModules #[{module := `Mathlib}] {} (loadExts := true)
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line == "" then break
    let .ok (.str raw) := Json.parse line | throw (IO.userError "frame")
    let ctx := Parser.mkInputContext raw "Header.lean"
    let (_, ps, _) ← Parser.parseHeader ctx
    let mut s := ps
    let mut env := env0
    let mut openDecls : List OpenDecl := []
    let mut currNamespace : Name := .anonymous
    let mut rows : Array Json := #[]
    let mut errors := 0
    repeat
      let pmctx : Parser.ParserModuleContext :=
        { env := env, options := {}, currNamespace := currNamespace, openDecls := openDecls }
      let (cmd, next, log) := Parser.parseCommand ctx pmctx s {}
      if Parser.isTerminalCommand cmd then break
      if next.pos <= s.pos then throw (IO.userError "progress")
      s := next
      if log.hasErrors then errors := errors + 1
      if cmd.getKind == `Lean.Parser.Command.open then
        let decl := cmd[1]
        if decl.getKind == `Lean.Parser.Command.openSimple then
          for stx in decl[0].getArgs do
            for ns in ResolveName.resolveNamespace env currNamespace openDecls stx.getId do
              env ← activateScopedAll env ns
              openDecls := OpenDecl.simple ns [] :: openDecls
        else if decl.getKind == `Lean.Parser.Command.openScoped then
          for stx in decl[1].getArgs do
            for ns in ResolveName.resolveNamespace env currNamespace openDecls stx.getId do
              env ← activateScopedAll env ns
      if cmd.getKind == `lemma || (cmd.getKind == ``Lean.Parser.Command.declaration &&
          cmd[1].getKind == ``Lean.Parser.Command.«theorem») then
        let sigs := signatures cmd
        if sigs.size == 1 then
          let sig := sigs[0]!
          let toks := (leavesAF sig).filter (· != "")
          if sig.hasMissing || toks.isEmpty then continue
          rows := rows.push (toJson toks)
    output.putStrLn (Json.arr #[toJson errors, .arr rows]).compress
    output.flush
