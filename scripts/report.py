#!/usr/bin/env python3
"""Regenerate tables/figures from saved measurements (no training, no test access).
    python scripts/report.py
Inputs: reports/runs/*.json (versioned) and $LVR_STORE/runs/*/per_example_dev.npz, metrics.jsonl.
Outputs: reports/summary.json, reports/summary.csv, reports/figures/*.png."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from lvr.models import block_macs  # noqa: E402
from lvr.data import N_QUERY, NUM_CLASSES, SEQ_LEN  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402
from lvr.stats import macro, paired_bootstrap  # noqa: E402

FIG = REPO / "reports" / "figures"
REF_D = 192


def anchor_flops(n_blocks: int) -> float:
    """Anchor = E + D + readout + n core blocks at reference width d=192, FFN 4d."""
    blk = block_macs(SEQ_LEN, REF_D, 4 * REF_D)
    return 2.0 * (2 * blk + N_QUERY * REF_D * NUM_CLASSES + n_blocks * blk)


ANCHORS = {f"{n}blk": anchor_flops(n) for n in (2, 4, 8, 12)}


def load_runs():
    runs = {}
    for p in sorted((REPO / "reports" / "runs").glob("*.json")):
        r = json.loads(p.read_text())
        if r["run_id"].startswith("smoke-"):
            continue
        npz = ROOT / "runs" / r["run_id"] / "per_example_dev.npz"
        r["_arr"] = dict(np.load(npz)) if npz.exists() else None
        runs[r["run_id"]] = r
    return runs


def points(r, split):
    """All evaluated inference settings: (name, mean_flops, macro_em)."""
    s = r[split]
    if "untied" in s:
        return [("untied", s["untied"]["mean_flops"], s["untied"]["macro_em"])]
    out = [(f"static/{k}", v["mean_flops"], v["macro_em"]) for k, v in s["static"].items()]
    out += [(f"policy/{b}", v["mean_flops"], v["macro_em"]) for b, v in s["policy"].items()]
    return out


def at_anchor(r, anchor, tol=0.10, split="dev_iid", kinds=("static", "policy", "untied")):
    """Best dev setting with mean FLOPs within +-tol of the anchor (selected on dev IID)."""
    c = [p for p in points(r, split) if abs(p[1] / anchor - 1) <= tol and p[0].split("/")[0] in kinds]
    return max(c, key=lambda p: p[2]) if c else None


def em_vec(r, split, name):
    a = r["_arr"]
    return None if a is None else a.get(f"{split}/{name}/em")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    runs = load_runs()
    summary = {"anchors_gflops": {k: v / 1e9 for k, v in ANCHORS.items()}, "runs": {}, "matched": {}}
    rows = []
    for rid, r in runs.items():
        e = {"params": r["params"], "train_flops": r["train_state"]["flops"],
             "examples": r["train_state"]["examples"], "gpu_active_h": r["train_state"]["active_s"] / 3600}
        for split in ("dev_iid", "dev_ood"):
            s = r[split]
            if "untied" in s:
                e[split] = {"em": s["untied"]["macro_em"], "gflops": s["untied"]["mean_flops"] / 1e9,
                            "per_task": {t: v["em"] for t, v in s["untied"]["per_task"].items()}}
            else:
                pol = s["policy"]["0"]
                best = max(s["static"].items(), key=lambda kv: kv[1]["macro_em"])
                e[split] = {"policy_em": pol["macro_em"], "policy_gflops": pol["mean_flops"] / 1e9,
                            "shuffled_em": pol["shuffled_within_task"]["macro_em"],
                            "shuffled_global_em": pol["shuffled_global"]["macro_em"],
                            "best_static": best[0], "best_static_em": best[1]["macro_em"],
                            "best_static_gflops": best[1]["mean_flops"] / 1e9,
                            "oracle_ub": s["oracle"]["upper_bound_em_macro"],
                            "oracle_gflops": s["oracle"]["mean_flops"] / 1e9,
                            "policy_per_task": {t: v["em"] for t, v in pol["per_task"].items()},
                            "policy_mean_sched": {t: v.get("mean_sched") for t, v in pol["per_task"].items()}}
        summary["runs"][rid] = e
        for split in ("dev_iid", "dev_ood"):
            for name, fl, em in points(r, split):
                rows.append({"run": rid, "split": split, "setting": name, "gflops": fl / 1e9, "macro_em": em})
    # matched-compute comparisons at anchors (dev IID selection; evaluated on dev IID and OOD)
    for an, af in ANCHORS.items():
        sel = {rid: at_anchor(r, af) for rid, r in runs.items()}
        sel = {k: v for k, v in sel.items() if v}
        summary["matched"][an] = {"selected": {k: {"setting": v[0], "gflops": v[1] / 1e9, "dev_iid_em": v[2]}
                                               for k, v in sel.items()}, "pairs": {}}
        ids = sorted(sel)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                pr = {}
                for split in ("dev_iid", "dev_ood"):
                    ea, eb = em_vec(runs[a], split, sel[a][0]), em_vec(runs[b], split, sel[b][0])
                    if ea is None or eb is None:
                        continue
                    task, diff = runs[a]["_arr"][f"{split}/task"], runs[a]["_arr"][f"{split}/difficulty"]
                    pr[split] = paired_bootstrap(ea, eb, task, diff)
                if pr:
                    summary["matched"][an]["pairs"][f"{a} - {b}"] = pr
    (REPO / "reports" / "summary.json").write_text(json.dumps(summary, indent=1))
    with open(REPO / "reports" / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["run", "split", "setting", "gflops", "macro_em"])
        w.writeheader(); w.writerows(rows)
    # frontier figures
    for split in ("dev_iid", "dev_ood"):
        fig, ax = plt.subplots(figsize=(7.5, 5))
        for rid, r in runs.items():
            pts = points(r, split)
            st = [p for p in pts if p[0].startswith("static")]
            po = sorted([p for p in pts if p[0].startswith("policy")], key=lambda p: p[1])
            un = [p for p in pts if p[0] == "untied"]
            if un:
                ax.scatter([p[1] / 1e9 for p in un], [p[2] for p in un], marker="*", s=120, label=rid, zorder=3)
            if st:
                sc = ax.scatter([p[1] / 1e9 for p in st], [p[2] for p in st], s=12, alpha=0.5, label=f"{rid} static")
                if po:
                    ax.plot([p[1] / 1e9 for p in po], [p[2] for p in po], "-o", ms=3, color=sc.get_facecolor()[0],
                            label=f"{rid} policy(beta)")
        for an, af in ANCHORS.items():
            ax.axvline(af / 1e9, color="0.85", lw=0.8, zorder=0)
        ax.set_xlabel("mean logical inference GFLOPs / example (analytic, padded L=80)")
        ax.set_ylabel(f"macro exact match ({split}, preliminary)")
        ax.legend(fontsize=6, ncol=2)
        ax.grid(alpha=0.2)
        fig.tight_layout(); fig.savefig(FIG / f"frontier_{split}.png", dpi=130); plt.close(fig)
    # training curves
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for rid in runs:
        mp = ROOT / "runs" / rid / "metrics.jsonl"
        if not mp.exists():
            continue
        ev = [json.loads(l) for l in mp.read_text().splitlines() if '"eval_frac"' in l]
        key = "dev_iid_macro" if ev and "dev_iid_macro" in ev[0] else "dev_iid_macro_policy"
        ev = [e for e in ev if key in e]
        if ev:
            ax.plot([e["flops"] for e in ev], [e[key] for e in ev], "-o", ms=2, label=f"{rid} ({key.split('_')[-1]})")
    ax.set_xscale("log"); ax.set_xlabel("cumulative logical training FLOPs"); ax.set_ylabel("dev IID macro EM (512/task subset)")
    ax.legend(fontsize=6); ax.grid(alpha=0.2)
    fig.tight_layout(); fig.savefig(FIG / "training_curves.png", dpi=130); plt.close(fig)
    # depth allocation by task x difficulty for adaptive runs
    for rid, r in runs.items():
        s = r["dev_iid"]
        if "policy" not in s:
            continue
        sbd = s["policy"]["0"].get("sched_by_diff")
        if not sbd:
            continue
        fig, ax = plt.subplots(figsize=(6, 3))
        for t, dd in sbd.items():
            ds = sorted(dd, key=int)
            ax.plot([int(d) for d in ds], [sum(dd[d]) for d in ds], "-o", ms=3, label=f"T{t}")
        ax.set_xlabel("nominal difficulty"); ax.set_ylabel("mean total core applications (argmax)")
        ax.set_title(rid, fontsize=9); ax.legend(fontsize=7); ax.grid(alpha=0.2)
        fig.tight_layout(); fig.savefig(FIG / f"depth_by_difficulty_{rid}.png", dpi=130); plt.close(fig)
    print(json.dumps({k: v for k, v in summary.items() if k != "matched"}, indent=1)[:4000])


if __name__ == "__main__":
    main()
