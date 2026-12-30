"""4.37 driver port check (recipe Addenda 4-5): the bundle driver body vs the error-capture port, on non-benchmark
fixtures, in one Lean environment. Every (tactic -> status, goals) reply must match. The port's E replies must
carry the Lean error text, and the bundle's carry none.

  python3 -I pe_driver437_test.py BUNDLE ENV_REPO TOOLCHAIN_BIN PORT_BODY WORKDIR
Prints aggregates and the fixture messages (fixtures are synthetic, not benchmark items).
"""
import json, os, sys

bundle, env_repo, tc, port, wd = sys.argv[1:6]
sys.path.insert(0, os.path.join(bundle, "code/evaldev"))
import mktemp  # noqa: E402
from driver_py import Driver  # noqa: E402

FIX = [  # (target text, [tactics])  -- synthetic fixtures only
    ("import Mathlib\n\ntheorem fx1 (a b : ℕ) (h : a = b) : b = a := by\n  sorry\n",
     ["rw [nonexistent_lemma_xyz]", "exact 1", "simp at h", "rw [h]", "omega", "U", "exact h.symm"]),
    ("import Mathlib\n\ntheorem fx2 (x : ℝ) (hx : 0 < x) : 0 < x ^ 2 + x := by\n  sorry\n",
     ["linarith", "have : (0:ℝ) < 1 := by norm_num", "nlinarith [sq_nonneg x]"]),
    ("import Mathlib\n\ntheorem fx3 (n : ℕ) : n + 0 = n := by\n  sorry\n",
     ["rfl_but_not_a_tactic", "induction n with", "exact foo", "simp"]),
    ("import Mathlib\n\ntheorem fx4 (a b c : ℕ) (h : a = b) (h2 : b = c) : a = c := by\n  sorry\n",
     ["rw [nonexistent_lemma_xyz]", "rw [h2] at nonexistent_hyp", "simp [nonexistent_simp_lemma]",
      "have k : a = c := nonexistent_term", "rw [Nat.add_comm]", "apply Nat.le_antisymm", "exact h.trans h2"]),
]
os.makedirs(wd, exist_ok=True)
bundle_body = mktemp.BODY
port_body = open(port).read()


def run(body, tag, text, tacs):
    mktemp.BODY = body
    cf, rf, tf = (os.path.join(wd, f"{x}_{tag}{e}") for x, e in (("cmd", ".fifo"), ("resp", ".fifo"), ("t", ".lean")))
    mktemp.write_temp(tf, text, cf, rf)
    d = Driver(env_repo, tc, tf, cf, rf, tac_timeout=60.0, stderr_path=os.path.join(wd, f"err_{tag}.log"))
    d.start()
    g0 = d.initial(timeout=600.0)
    out = [("init", "O" if g0 is not None else None, g0)]
    if g0 is None:                      # driver did not start (e.g. body failed to compile): see err_<tag>.log
        d.close(); return out
    for t in tacs:
        st, g = d.undo() if t == "U" else d.tactic(t)
        out.append((t, st, g))
        if st == "C":
            break
    d.end(); d.close()
    return out


agree = total = 0; e_port_msg = e_bundle_msg = n_e = 0; abort_only = 0
for k, (text, tacs) in enumerate(FIX):
    a = run(bundle_body, f"b{k}", text, tacs)
    b = run(port_body, f"p{k}", text, tacs)
    for (t, sa, ga), (_, sb, gb) in zip(a, b):
        total += 1
        same = sa == sb and (sa == "E" or ga == gb)
        agree += same
        if sa == "E" or sb == "E":
            n_e += 1; e_bundle_msg += bool(ga); e_port_msg += bool(gb and gb[0])
            msg = (gb[0] if gb else "")
            abort_only += ("abortTactic" in msg)
            print("E", json.dumps({"fixture": k, "tactic": t, "bundle_status": sa, "port_status": sb,
                                   "port_err": msg[:300]}, ensure_ascii=False))
        elif not same:
            print("MISMATCH", json.dumps({"fixture": k, "tactic": t, "bundle": [sa, ga], "port": [sb, gb]},
                                         ensure_ascii=False))
    print("FIXTURE", k, "bundle", [x[1] for x in a], "port", [x[1] for x in b])
print("DRV437", json.dumps({"calls": total, "status_and_goals_agree": agree, "E_calls": n_e,
                            "E_with_text_port": e_port_msg, "E_with_text_bundle": e_bundle_msg,
                            "E_text_abortTactic_only": abort_only}))
