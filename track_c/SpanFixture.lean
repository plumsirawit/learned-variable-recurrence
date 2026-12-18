module
public meta import ProofSpan

theorem α_direct : True := by trivial
theorem nested : have _h : True := by trivial
                 True := by trivial
theorem fields : True ∧ True where
  left := by trivial
  right := by trivial
theorem ternary : (if True then True else False) := by simp
theorem directTerm : True := True.intro
