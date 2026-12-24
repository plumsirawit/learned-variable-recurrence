import Lean
open Lean

-- Read parser signatures only. Never execute or elaborate source commands.
-- Variant of custody/Surface.lean that mirrors the real frontend's parse context:
-- after an `open` command, scoped parser extensions of the opened namespaces are
-- activated and openDecls updated (as Lean.Elab.OpenDecl.elabOpenDecl does), so
-- subsequent commands parse with the same parser context as `lean <file>`.
-- No declaration is ever elaborated; only `open` commands affect parser state.
private partial def leaves (stx : Syntax) : Array String := Id.run do
  match stx with
  | .node _ _ xs => return xs.flatMap leaves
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
        let #[sig] := signatures cmd | continue
        let toks := (leaves sig).filter (· != "")
        if sig.hasMissing || toks.isEmpty || toks.contains "by" then continue
        rows := rows.push (toJson toks)
    output.putStrLn (Json.arr #[toJson errors, .arr rows]).compress
    output.flush
