"""Read-only weight/optimizer statistics of January checkpoints (Slurm CPU; aggregates only).
  python jckpt_stats.py RUN_DIR [RUN_DIR ...]
For every kept ckpt_<step>.pt: per block, RMS and top singular value (8 power iterations) of each 2-D weight, norm gains,
and the Muon momentum-buffer RMS per block; plus embedding RMS, final-norm gain and gamma (R-LN-inj). One JSON line per
checkpoint; nothing is written next to the checkpoints.
"""
import glob
import json
import os
import re
import sys

import torch


def top_sv(W, it=8):
    W = W.float(); v = torch.randn(W.shape[1], generator=torch.Generator().manual_seed(0))
    for _ in range(it):
        u = W @ v; u /= u.norm() + 1e-12; v = W.T @ u; v /= v.norm() + 1e-12
    return float((W @ v).norm())


for run in sys.argv[1:]:
    for f in sorted(glob.glob(os.path.join(run, "ckpt_*.pt")), key=lambda p: int(re.findall(r"\d+", os.path.basename(p))[0])):
        ck = torch.load(f, map_location="cpu", weights_only=False)
        sd = ck["model"]; blocks = {}
        for k, v in sd.items():
            m = re.match(r"blocks\.(\d+)\.(.*)", k)
            if not m:
                continue
            b, name = int(m.group(1)), m.group(2)
            d = blocks.setdefault(b, {})
            if v.ndim == 2:
                d[name] = {"rms": round(float(v.float().pow(2).mean().sqrt()), 5), "sv1": round(top_sv(v), 3)}
            elif "weight" in name and v.ndim == 1:
                d[name] = {"gain_mean": round(float(v.float().mean()), 4), "gain_max": round(float(v.float().abs().max()), 4)}
        # Muon momentum buffers (second optimizer when optim == muon), matched to parameters by order
        mu_rms = {}
        opts = ck.get("opts", [])
        if len(opts) == 2:
            names = [k for k, v in sd.items() if k.startswith("blocks.") and v.ndim == 2]
            st = opts[1]["state"]
            for i, n in enumerate(names):
                if i in st and "buf" in st[i]:
                    b = int(n.split(".")[1]); mu_rms.setdefault(b, []).append(float(st[i]["buf"].float().pow(2).mean().sqrt()))
        out = {"run": os.path.basename(run.rstrip("/")), "step": ck["step"],
               "emb_rms": round(float(sd["emb.weight"].float().pow(2).mean().sqrt()), 5) if "emb.weight" in sd else None,
               "final_ln_gain_mean": round(float(sd["ln.weight"].float().mean()), 4) if "ln.weight" in sd else None,
               "gamma_l2": round(float(sd["gamma"].float().norm()), 4) if "gamma" in sd else None,
               "blocks": {b: {"max_sv1": max(x["sv1"] for x in d.values() if "sv1" in x),
                              "mean_rms": round(sum(x["rms"] for x in d.values() if "rms" in x) / max(1, sum(1 for x in d.values() if "rms" in x)), 5),
                              "ln_gain_max": max([x["gain_max"] for x in d.values() if "gain_max" in x] or [0]),
                              "muon_buf_rms": round(sum(mu_rms.get(b, [0])) / max(1, len(mu_rms.get(b, []))), 7)}
                          for b, d in sorted(blocks.items())}}
        print(json.dumps(out), flush=True)
        del ck
