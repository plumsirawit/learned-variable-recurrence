-- Append to the pinned DirectReplay.lean definitions in place of its single-query main.
unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let line ← (← IO.getStdin).getLine
  let j ← IO.ofExcept (Json.parse line)
  let (src, path, queries) ← IO.ofExcept
    (fromJson? (α := String × String × Array (String × Nat × Nat)) j)
  let input := Parser.mkInputContext src path
  let (header, parser, messages) ← Parser.parseHeader input
  let opts := Elab.async.set {} false
  let mainMod := ((path.dropEnd 5).toString.replace "/" ".").toName
  let (env, msgs) ← processHeader header opts messages input (mainModule := mainMod)
  let state ← IO.processCommands input parser (Command.mkState env msgs opts)
  let mut answers : Array String := #[]
  for (goals, lo, hi) in queries do
    if state.commandState.messages.hasErrors then
      answers := answers.push "prefix_error"
    else
      let mut results := #[]
      for tree in state.commandState.infoState.trees do
        results := results ++ (← inspectStep src goals lo hi tree)
      answers := answers.push (match results.toList with
        | [] => "missing"
        | [one] => one
        | _ => "ambiguous")
  IO.println (toJson answers).compress
