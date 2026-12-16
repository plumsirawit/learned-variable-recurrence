/- Export every non-internal Mathlib theorem/definition: name, kind, module, pretty-printed type (JSONL).
   Usage (from the Lean project dir): lake env lean <this file>  → /tmp/lvr-spongn/premises/premises_all.jsonl -/
import Mathlib
open Lean Meta Elab Command

def kindOf : ConstantInfo → Option String
  | .thmInfo _ => some "thm" | .defnInfo _ => some "def" | .axiomInfo _ => some "axiom"
  | .inductInfo _ => some "induct" | .ctorInfo _ => some "ctor" | _ => none

#eval show CommandElabM Unit from do
  let env ← getEnv
  let h ← IO.FS.Handle.mk "/tmp/lvr-spongn/premises/premises_all.jsonl" .write
  let mut n := 0
  for i in [:env.header.moduleNames.size] do
    let mod := env.header.moduleNames[i]!
    unless (`Mathlib).isPrefixOf mod || (`Init).isPrefixOf mod || (`Std).isPrefixOf mod || (`Batteries).isPrefixOf mod do continue
    for ci in env.header.moduleData[i]!.constants do
      let nm := ci.name
      if Name.isInternalDetail nm then continue
      let some k := kindOf ci | continue
      let ty ← liftTermElabM do
        try
          pure (toString (← ppExpr ci.type))
        catch _ => pure ""
      let ty := String.ofList (ty.toList.take 1000)
      h.putStrLn (Json.compress (Json.mkObj [("name", toString nm), ("kind", k), ("module", toString mod), ("type", ty)]))
      n := n + 1
  IO.println s!"exported {n}"
