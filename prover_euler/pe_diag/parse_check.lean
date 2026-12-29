import Mathlib
/-! C1 diagnosis D3 parse share: the frozen driver's parse test, `Parser.runParserCategory env `tactic text`
(driver_body.lean), at the pin with `import Mathlib`. Input $PE_PARSE_IN: one tactic per line, UTF-8 hex-encoded.
Output $PE_PARSE_OUT: one line per input, 1 = parses, 0 = does not. -/
open Lean Elab Command

def unhex (s : String) : String :=
  let d (c : Char) : Nat := if c.isDigit then c.toNat - 48 else c.toLower.toNat - 87
  let cs := s.toList.toArray
  let bytes := (List.range (cs.size / 2)).map fun i => (d cs[2*i]! * 16 + d cs[2*i+1]!).toUInt8
  String.fromUTF8! ⟨bytes.toArray⟩

#eval show CommandElabM Unit from do
  let env ← getEnv
  let some inp ← (IO.getEnv "PE_PARSE_IN" : IO (Option String)) | throwError "PE_PARSE_IN unset"
  let some outp ← (IO.getEnv "PE_PARSE_OUT" : IO (Option String)) | throwError "PE_PARSE_OUT unset"
  let lines ← (IO.FS.lines inp : IO (Array String))
  let h ← IO.FS.Handle.mk outp .write
  let mut ok : Nat := 0
  for l in lines do
    let t := unhex l
    match Parser.runParserCategory env `tactic t with
    | .ok _ => h.putStrLn "1"; ok := ok + 1
    | .error _ => h.putStrLn "0"
  h.flush
  logInfo m!"PARSE_DONE {lines.size} ok={ok}"
