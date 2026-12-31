"""Unit test of the target-preserving projection (synthetic goals only)."""
import sys; sys.path.insert(0, "/cluster/home/spongnakintr/lvr-prover-euler/prover_euler/jan")
import jdata as J
g1 = "case h\n" + "\n".join(f"h{i} : a{i} = b{i} + {'x'*40}" for i in range(40)) + "\n⊢ f x =\n    g y"
g2 = "x : Nat\n⊢ x = x"
s, st = J.project([g1, g2]); print(st, len(s), s.endswith("⊢ f x =\n    g y"), "⋯" in s, s.startswith("case h\nh0"), "h39" in s)
print(J.project(["⊢ " + "y"*1300]))[1] if False else print(J.project(["⊢ " + "y"*1300])[1])
print(J.project(["a : b\n⊢ c"]))
