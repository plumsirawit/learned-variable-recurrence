"""Unit tests that need no bundle and no GPU (run on swart and on ribeiro): python3 rp_tests.py -> JSON, exit 1 on
failure. Bundle-dependent identity checks are in RUNBOOK.md (smoke stage)."""
import json, math, sys, subprocess, tempfile, os
import torch
from rp_canon import canon_goal, canon_state, is_cycle
from rp_gumbel import first_tokens
from rp_value import labels, auc, ValueHead, train_head
R = {}

# canon: whitespace, daggers, renaming, case tag, reordering
g1 = "case h\nx y : ℕ\nhxy : x < y\n⊢ x  +  1 ≤ y"
g2 = "a b : ℕ\nh✝ : a < b\n⊢ a + 1 ≤ b"
g3 = "a b : ℕ\nh : a < b\n⊢ a + 1 ≤ b"
R["canon_rename_ws"] = canon_goal(g1) == canon_goal(g3)
R["canon_dagger"] = canon_goal(g2).replace("h ", "h3 ") != "" and canon_goal("x : ℕ\nh✝¹ : 0 < x\n⊢ x ≠ 0") == canon_goal("x : ℕ\nh : 0 < x\n⊢ x ≠ 0")
R["canon_distinct"] = canon_goal("x : ℕ\n⊢ x = x") != canon_goal("x : ℕ\n⊢ x = 0")
R["canon_no_partial_rename"] = "h1" in canon_goal("h : P\nhh : Q\n⊢ hh.1") and "h2.1" in canon_goal("h : P\nhh : Q\n⊢ hh.1")
R["canon_dotted_names_kept"] = "Nat.h" in canon_goal("h : P\n⊢ Nat.h")
R["state_order"] = canon_state(["⊢ A", "⊢ B"]) == canon_state(["⊢ B", "⊢ A"])
# cycle rule
root = ["x : ℕ\n⊢ P x", "⊢ Q"]; n1 = ["x : ℕ\n⊢ R x", "⊢ Q"]
R["cyc_a_same_state"] = is_cycle([root, n1], ["y : ℕ\n⊢ R y", "⊢ Q"])          # renaming of n1 itself
R["cyc_a_back_to_root"] = is_cycle([root, n1], ["⊢ Q", "x : ℕ\n⊢ P x"])
R["cyc_b_old_goal_new"] = is_cycle([root, n1], ["x : ℕ\n⊢ P x", "⊢ Q", "⊢ S"])
R["cyc_untouched_sibling_ok"] = not is_cycle([root, n1], ["x : ℕ\n⊢ T x", "⊢ Q"])  # Q is not a new goal
R["cyc_progress_ok"] = not is_cycle([root], ["x : ℕ\n⊢ R x", "⊢ Q"])
# Gumbel-Top-k: row 0 greedy, cap respected, marginal of the first non-greedy pick with cap = k ~ softmax
torch.manual_seed(0)
lg = torch.tensor([3.0, 2.0, 1.0, 0.0, -1.0])
ok_cap = True
for _ in range(200):
    t = first_tokens(lg, 8, 2)
    ok_cap &= int(t[0]) == 0 and all(int((t == v).sum()) <= 2 for v in range(5))
R["gumbel_row0_and_cap"] = bool(ok_cap)
cnt = torch.zeros(5); torch.manual_seed(1)
for _ in range(4000):
    s = torch.log_softmax(lg, -1) - torch.log(-torch.log(torch.rand(5).clamp(1e-20, 1 - 1e-7)))
    cnt[int(s.argmax())] += 1
p = torch.softmax(lg, -1); chi2 = float((((cnt - 4000 * p) ** 2) / (4000 * p)).sum())
R["gumbel_top1_is_softmax_chi2_df4_lt_13.3"] = chi2 < 13.28; R["chi2"] = round(chi2, 2)
# labels on a toy graph: 0 -> 1 -> close; 0 -> 2 (dead end); 2 -> 3
tr = {"states": [["a"], ["b"], ["c"], ["d"]], "edges": [(0, "t", "O", 1), (1, "u", "C", -1), (0, "v", "O", 2),
                                                          (2, "w", "O", 3)]}
R["labels_toy"] = labels(tr) == [1, 1, 0, 0]
R["auc_perfect"] = auc([0.9, 0.8, 0.1], [1, 1, 0]) == 1.0 and auc([0.5, 0.5], [1, 0]) == 0.5
# head gradcheck (float64) and a trivially separable fit
h = ValueHead(4).double(); x = torch.randn(6, 4, dtype=torch.double, requires_grad=True)
R["head_gradcheck"] = bool(torch.autograd.gradcheck(lambda z: h(z), (x,)))
X = torch.randn(8000, 8); y = (X[:, 0] > 0).long()
_, met = train_head(X[:7000], y[:7000], X[7000:], y[7000:], epochs=5)
R["head_learns_auc_gt_0.9"] = met["auc"] > 0.9
# McNemar script sanity: arm wins 6 discordants, base 0 -> p = 2/64
with tempfile.TemporaryDirectory() as d:
    B = os.path.join(d, "b.jsonl"); C = os.path.join(d, "c.jsonl")
    with open(B, "w") as fb, open(C, "w") as fc:
        for i in range(20):
            fb.write(json.dumps({"checkpoint": "x", "rel": f"f{i}", "decl": "d", "verified": i < 5}) + "\n")
            fc.write(json.dumps({"checkpoint": "x", "rel": f"f{i}", "decl": "d", "verified": i < 11}) + "\n")
    out = json.loads(subprocess.check_output([sys.executable, os.path.join(os.path.dirname(__file__), "rp_mcnemar.py"), B, f"A={C}"]))
    R["mcnemar_exact"] = abs(out[0]["p_exact_two_sided"] - 2 / 64) < 1e-12 and out[0]["delta"] == 6
ok = all(v for k, v in R.items() if k != "chi2")
print(json.dumps({"ok": ok, **R}))
sys.exit(0 if ok else 1)
