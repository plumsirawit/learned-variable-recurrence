module
public meta import TrackCProbe
public section
theorem cheapGate (x : Nat) : x = x := by trackCProbe 1; rfl
theorem expensiveGate (x y z : Nat) (a : x = y) (b : y = z) : x = z := by
  trackCProbe 2
  exact a.trans b
theorem skipGate (x y z : Nat) (a : x = y) (b : y = z)
    (u01 u02 u03 u04 u05 u06 u07 u08 u09 u10 u11 u12 u13 u14 u15 u16 u17 u18 u19 u20
     u21 u22 u23 u24 u25 u26 u27 u28 u29 u30 u31 u32 u33 u34 u35 u36 u37 u38 u39 u40 : Nat) :
    x = z := by trackCProbe 3; exact a.trans b
