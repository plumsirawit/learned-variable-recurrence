unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let j ← IO.ofExcept (Json.parse (← (← IO.getStdin).getLine))
  let (src,path,blocks) ← IO.ofExcept (fromJson? (α := String × String × Array (Array Query)) j)
  let input := Parser.mkInputContext src path
  let (header, parser, messages) ← Parser.parseHeader input
  let opts := Elab.async.set {} false
  let mainMod := ((path.dropEnd 5).toString.replace "/" ".").toName
  let (env, msgs) ← processHeader header opts messages input (mainModule := mainMod)
  let state ← IO.processCommands input parser (Command.mkState env msgs opts)
  let mut answers : Array String := #[]
  for queries in blocks do
    if state.commandState.messages.hasErrors then
      answers := answers.push "prefix_error"
    else
      answers := answers.push (← replayBlock src state.commandState.infoState.trees queries)
  IO.println (toJson answers).compress
