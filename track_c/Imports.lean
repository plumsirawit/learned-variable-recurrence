import Lean
import Std
open Lean
set_option maxHeartbeats 0 in
run_cmd do
  let env ← getEnv
  let names := env.header.moduleNames
  for i in [:names.size] do
    let deps := env.header.moduleData[i]!.imports.map fun imp => imp.module.toString
    IO.println ("MOD " ++ (toJson (names[i]!.toString, deps)).compress)
