module
public meta import TrackCProbe
public section
theorem testBoth (x y : Nat) (h : x = y) : 0 + x = y := by
  trackCProbe 1 "Nat.zero_add" "h"
  rw [Nat.zero_add, h]
theorem testEarly (x : Nat) : 0 + x = x := by
  trackCProbe 2 "Nat.zero_add" "unknownRewriteName"
  rw [Nat.zero_add]
theorem testNoEquality (x : Nat) : True := by
  trackCProbe 3 "Nat.add_zero" "Nat.zero_add"
  trivial
