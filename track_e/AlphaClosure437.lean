import Lean.Elab.Frontend
import Lean.Util.FoldConsts
open Lean

-- Only dependency counts and flags leave the offline process.
private def traceUses (env : Environment) (blocked : NameSet) (root : Name) :
    IO (Nat × Bool × Bool) := do
  let mut stack := #[root]
  let mut seen : NameSet := {}
  let mut hit := false
  let mut unknown := false
  let mut count := 0
  while !stack.isEmpty do
    let n := stack.back!
    stack := stack.pop
    if seen.contains n then continue
    seen := seen.insert n
    if blocked.contains n then hit := true
    let some idx := env.getModuleIdxFor? n | unknown := true; continue
    let owner := env.header.moduleNames[idx.toNat]!
    if !((`Foundation).isPrefixOf owner || (`AlphaCentauri).isPrefixOf owner) then continue
    let some info := env.find? n | unknown := true; continue
    count := count + 1
    if info.isAxiom then unknown := true
    for dep in info.getUsedConstantsAsSet do
      stack := stack.push dep
  return (count, hit, unknown)

unsafe def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let imports := args.toArray.map fun s => ({module := s.toName, importAll := true} : Import)
  let env ← importModules imports {}
  let a :: b :: rest := (← (← IO.getStdin).readToEnd).splitOn "\n"
    | throw (IO.userError "missing controls")
  let blocked := NameSet.ofList [a.toName, b.toName]
  for item in rest do
    let [kind,m,n] := item.splitOn " " | throw (IO.userError "request")
    let some idx := env.getModuleIdxFor? n.toName | throw (IO.userError "owner")
    unless env.header.moduleNames[idx.toNat]! == m.toName do throw (IO.userError "module")
    if kind == "proof" then
      let some (.thmInfo _) := env.find? n.toName | throw (IO.userError "control")
    else
      unless kind == "definition" do throw (IO.userError "kind")
      let some (.defnInfo info) := env.find? n.toName | throw (IO.userError "target")
      if info.safety != .safe then throw (IO.userError "safety")
    let (count, hit, unknown) ← traceUses env blocked n.toName
    IO.println (Json.arr #[toJson count, toJson hit, toJson unknown]).compress
  IO.println "COMPLETE"
