import Mathlib
/-! C1 diagnosis D2 (Science spec 89d713a7): dump every Mathlib theorem / instance constant with its kind,
deprecation and internal flags, module and declaration range, one JSON object per line, to $PE_DUMP_OUT.
Run in each environment (pin 0c200c9b and post-pin e06742a) with `lake env lean dump_decls.lean`. -/
open Lean Elab Command Meta

#eval show CommandElabM Unit from do
  let env ← getEnv
  let some out ← (IO.getEnv "PE_DUMP_OUT" : IO (Option String)) | throwError "PE_DUMP_OUT unset"
  let h ← IO.FS.Handle.mk out .write
  let mut n : Nat := 0
  for mi in [0:env.header.moduleNames.size] do
   let mod := env.header.moduleNames[mi]!
   unless mod.getRoot == `Mathlib do continue
   let md := env.header.moduleData[mi]!
   for (nm, ci) in md.constNames.zip md.constants do
    let inst := isInstanceCore env nm
    let kind : String := match ci with
      | ConstantInfo.thmInfo _ => "thm"
      | ConstantInfo.defnInfo _ => if inst then "inst" else ""
      | _ => ""
    if kind == "" then continue
    let r? ← findDeclarationRanges? nm
    let (l, el, sl, sc) := match r? with
      | some r => (r.range.pos.line, r.range.endPos.line, r.selectionRange.pos.line, r.selectionRange.pos.column)
      | none => (0, 0, 0, 0)
    let j := Json.mkObj [("n", toJson nm.toString), ("k", toJson kind), ("i", toJson inst),
      ("d", toJson (Linter.isDeprecated env nm)), ("x", toJson nm.isInternal), ("m", toJson mod.toString),
      ("l", toJson l), ("el", toJson el), ("sl", toJson sl), ("sc", toJson sc)]
    h.putStrLn j.compress
    n := n + 1
  h.flush
  logInfo m!"DUMP_DONE {n}"
