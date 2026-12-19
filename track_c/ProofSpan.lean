-- Observe only the outer declaration value. Forward elaboration unchanged.
module
public meta import Lean
public meta section
open Lean Elab Command

namespace TrackCSpan

@[command_elab Lean.Parser.Command.declaration]
def observe : CommandElab := fun stx => do
  let d := stx[1]
  if d.isOfKind ``Lean.Parser.Command.«theorem» then
    let value := d[3]
    let simple := value.isOfKind ``Lean.Parser.Command.declValSimple
    let direct := simple && value[1].isOfKind ``Lean.Parser.Term.byTactic
    let row := Json.mkObj [
      ("id", toJson (d[1].getPos? true |>.map (·.byteIdx))),
      ("assign", toJson (value[0].getPos? true |>.map (·.byteIdx))),
      ("body", toJson (value[1].getPos? true |>.map (·.byteIdx))),
      ("tail", toJson (value[1].getTailPos? true |>.map (·.byteIdx))),
      ("kind", toJson (toString value.getKind)),
      ("direct", toJson direct)]
    IO.println s!"SPAN {row.compress}"
  throwUnsupportedSyntax

end TrackCSpan
