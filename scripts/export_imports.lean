/- Export the direct imports of every module in the environment (for accessible-premise filtering).
   Usage (Lean project dir): lake env lean <this file> → /tmp/lvr-spongn/premises/imports.jsonl -/
import Mathlib
open Lean Elab Command

#eval show CommandElabM Unit from do
  let env ← getEnv
  let h ← IO.FS.Handle.mk "/tmp/lvr-spongn/premises/imports.jsonl" .write
  for i in [:env.header.moduleNames.size] do
    let mod := env.header.moduleNames[i]!
    let imps := env.header.moduleData[i]!.imports.map (fun im => Json.str (toString im.module))
    h.putStrLn (Json.compress (Json.mkObj [("module", toString mod), ("imports", Json.arr imps)]))
  IO.println s!"modules {env.header.moduleNames.size}"
