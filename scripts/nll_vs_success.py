"""Science v2 Phase B (CPU): does held-out tactic NLL predict Lean-verified success, and does the answer depend on
the inference budget? Uses every harness-v2 +auto dev search (710 theorems) and the final dev_nll_char of its policy.
Success at budget e = theorems verified with <= e expansions (from the same run: best-first is anytime, so a run with
max_exp 32 contains the e < 32 results). Multi-run arms are averaged; pass@R is the union."""
import glob, json, itertools
import numpy as np
P2, M4 = "/tmp/lvr-spongn/runs_p2", "/tmp/lvr-spongn/runs_m4"
ARMS = {  # arm: (policy dir, [dev search dirs])
    "S16":  ("rtok_S16_lr0.0003", ["dev_rtok/auto_rtok_S16_lr0.0003"]),
    "B16":  ("rtok_B16_lr0.0003", ["dev_rtok/auto_rtok_B16_lr0.0003"]),
    "S16P": ("rtok_S16P_lr0.001", ["dev_rtok/auto_rtok_S16P_lr0.001", "dev_rtok_rep2/auto_rtok_S16P_lr0.001", "dev_rtok_rep3/auto_rtok_S16P_lr0.001"]),
    "C":    ("rtok_C_lr0.001", ["dev_rtok/auto_rtok_C_lr0.001", "dev_rtok_noise/auto_rtok_C_lr0.001", "dev_rtok_rep3/auto_rtok_C_lr0.001"]),
    "CP":   ("rtok_CP_lr0.001", ["dev_rtok_s2/auto_rtok_CP_lr0.001", "dev_rtok_rep2/auto_rtok_CP_lr0.001", "dev_rtok_rep3/auto_rtok_CP_lr0.001"]),
    "v1 (C lr3e-4)": ("tg_auto_v1", ["dev_hv2/auto_tg_auto_v1"]),
    "P2-C": ("p2C_auto_lr0.0003", ["dev_hv2/auto_p2C_auto_lr0.0003"]),
    "P2-EI2": ("p2EI2_auto_lr5e-05", ["dev_hv2/auto_p2EI2_auto_lr5e-05"]),
}
BUD = [1, 2, 4, 8, 16, 32]
def runres(d):
    out = {}
    for f in glob.glob(f"{P2}/{d}/results_*.jsonl"):
        for l in open(f):
            r = json.loads(l); out[(r["file"], r["decl"])] = r["exp"] if r.get("verified", r["solved"]) else None
    assert len(out) == 710, (d, len(out)); return out
rows = {}
for a, (pol, ds) in ARMS.items():
    nll = json.load(open(f"{M4}/{pol}/result.json"))["final"]["dev_nll_char"]
    rs = [runres(d) for d in ds]
    at = {e: np.mean([sum(1 for v in r.values() if v is not None and v <= e) for r in rs]) for e in BUD}
    rows[a] = dict(nll=nll, R=len(rs), at=at, passR=len({t for r in rs for t, v in r.items() if v is not None}))
print(f"{'arm':14s} {'NLL':>6s} R " + " ".join(f"e<={e:<3d}" for e in BUD) + "  pass@R")
for a, v in sorted(rows.items(), key=lambda kv: kv[1]["nll"]):
    print(f"{a:14s} {v['nll']:.3f} {v['R']} " + " ".join(f"{v['at'][e]:6.1f}" for e in BUD) + f"  {v['passR']}")
def spearman(x, y):
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y)); return float(np.corrcoef(rx, ry)[0, 1])
A = list(rows); x = [-rows[a]["nll"] for a in A]
print("\nSpearman(-NLL, verified@e) over", len(A), "policies:", {e: round(spearman(x, [rows[a]["at"][e] for a in A]), 2) for e in BUD})
same = [a for a in A if a not in ("P2-EI2",)]
print("  without EI2 (trained on found proofs):", {e: round(spearman([-rows[a]["nll"] for a in same], [rows[a]["at"][e] for a in same]), 2) for e in BUD})
json.dump(rows, open("reports/science_v2/nll_vs_success.json", "w"), indent=1, default=float)
