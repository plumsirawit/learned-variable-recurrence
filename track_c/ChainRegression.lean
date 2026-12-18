module
public meta import TrackCProbe
public section
theorem chainEquality (x y : Nat) (h : x = y) : 0 + x = y := by trackCProbe 1; simpa using h
theorem chainTrivial (n : Nat) : n + 0 = n := by trackCProbe 2; simp
theorem chainHard (x y : Nat) : 0 + x + y = y + x := by trackCProbe 3; simp [Nat.add_comm]
