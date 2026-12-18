module
public meta import TrackCProbe
public section
theorem sanityRefl (x : Nat) : x = x := by trackCProbe 1; rfl
theorem sanityAssumption (p : Prop) (h : p) : p := by trackCProbe 2; exact h
theorem sanityOmega (n : Nat) : 0 ≤ n := by trackCProbe 3; exact Nat.zero_le n
theorem sanityPoly {α : Type _} (p : α → Prop) (a : α) (q : p a) : p a := by trackCProbe 4; exact q
-- This true theorem cannot be closed by assumption without an illicit self-reference.
theorem sanitySelf (x y : Nat) : x + y = y + x := by trackCProbe 5; exact Nat.add_comm x y
