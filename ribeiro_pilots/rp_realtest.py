"""Real-harness test of the three hooks with the bundle's UNCHANGED TheoremSearch + Lean driver and a scripted
policy (no model), on a toy theorem: (1) CYC: a tactic that re-creates the root up to renaming is discarded and the
search still solves; the base arm instead creates a node for it; (2) V: lam = 0 reproduces the unhooked search's
event sequence exactly; lam > 0 with a stub scorer changes the expansion order as designed; (3) the trace recorder
is pure observation (identical events and outcome with --trace on/off) and its labels mark the proof path.
Usage: rp_realtest.py BUNDLE ENV_REPO TOOLCHAIN_BIN WORKDIR -> JSON, exit 1 on failure."""
import json, os, sys
B, ENV, TC, W = sys.argv[1:5]
here = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(B, "code/evaldev"), os.path.join(B, "code/anc12"), here):
    sys.path.insert(0, p)
import torch  # noqa: E402
import search  # noqa: E402
import rp_trace, rp_hooks, rp_value  # noqa: E402
os.makedirs(W, exist_ok=True)
TEXT = ("import Mathlib\n\ntheorem rp_toy (x : ℕ) (h : x = 1) : x + 0 = 1 := by sorry\n")
ROOT_REN = "(revert h; intro h2)"        # same state as the root up to hypothesis renaming -> CYC (a)
STEP = "rw [Nat.add_zero]"
CLOSE = "exact h"


class Scripted:
    """Returns fixed candidates (best first) by goal text; records every sample call (goal text)."""
    dev = torch.device("cpu")

    def __init__(self):
        self.calls = []

    def sample(self, goal, k=8, temp=1.0, **kw):
        self.calls.append(goal)
        if "x + 0 = 1" in goal:
            return [(ROOT_REN, -0.1), (STEP, -0.5)]
        if "⊢ x = 1" in goal:
            return [("simp at h", -0.2), (CLOSE, -0.3)]
        return [("skip", -0.1)]


class StubScorer:
    def logv_text(self, t):
        return 0.0 if "⊢ x = 1" in t else -5.0


def run(tag, arm="base", lam=None, trace=False):
    pol = Scripted()
    ts = search.TheoremSearch(pol, ENV, TC, W, tag=tag, max_exp=8, k=8, clock_s=600.0, tac_timeout=20.0)
    T = rp_trace.attach(ts.d, trace=trace, cyc=arm == "cyc")
    proxy = rp_hooks.install_value_priority(ts, StubScorer(), lam) if lam is not None else None
    try:
        res = ts.run(TEXT, sample_seed=41, rel="Toy.lean", decl="rp_toy")
    finally:
        rp_hooks.uninstall(ts)
    return res, pol.calls, T, proxy


R = {}
b, bc, bT, _ = run("base")
c, cc, cT, _ = run("cyc", arm="cyc")
v0, v0c, _, _ = run("v0", lam=0.0)
v5, v5c, _, px = run("v5", lam=1.0)
t, tc_, tT, _ = run("tr", trace=True)
R["base_solved_verified"] = b["solved_at"] is not None and bool(b["verified"])
R["base_expansions_calls"] = [b["expansions"], len(bc)]
R["cyc_discarded_1"] = cT["cyc_discards"] >= 1 and cT["cyc_root"] >= 1
R["cyc_solved_verified"] = c["solved_at"] is not None and bool(c["verified"])
R["cyc_no_renamed_root_expansion"] = not any("h2" in g for g in cc)
R["base_expanded_renamed_root"] = any("h2" in g for g in bc)
R["v_lam0_identical"] = (v0c == bc and v0["solved_at"] == b["solved_at"] and v0["candidates_tried"] == b["candidates_tried"])
R["v_lam1_prefers_valued_child"] = (len(v5c) >= 2 and "⊢ x = 1" in v5c[1]) and px.calls >= 1
R["trace_identical"] = tc_ == bc and t["solved_at"] == b["solved_at"]
lab = rp_value.labels(rp_trace.export(tT))
states = rp_trace.export(tT)["states"]
R["trace_labels_root_and_step_positive"] = bool(lab) and lab[0] == 1 and any(
    y == 1 and any("⊢ x = 1" in g for g in s) for s, y in zip(states, lab))
R["trace_n_states_edges"] = [len(states), len(rp_trace.export(tT)["edges"])]
ok = all(v for k, v in R.items() if not isinstance(v, list))
print(json.dumps({"ok": ok, **R}))
sys.exit(0 if ok else 1)
