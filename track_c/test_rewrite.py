from rewrite import patch
for s in [" ","\n  "]:
    for lhs,rhs in [("← lemma_x n","lemma_y"),("lemma_y","lemma_x n")]:
        sample = "module\ntheorem f (n : ℕ) : n = n := by"+s+f"rw [{lhs}, {rhs}, h]"
        out,p = patch(sample)
        assert p=={2:"f"} and 'trackCProbe 2 "lemma_x n" "lemma_y"' in out
        assert f"rw [{lhs}, {rhs}, h]" in out
for bad in ["rw [a]","rw [a, ← a]","rw [a, f (g x)]","simp [a,b]","rw [h, ?b]"]:
    sample = "module\ntheorem f : True := by "+bad
    assert patch(sample)==(sample,{})
