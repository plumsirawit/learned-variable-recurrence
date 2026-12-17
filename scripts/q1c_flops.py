#!/usr/bin/env python3
"""Q1c: measured training FLOPs per optimiser step for each GR architecture (forward + backward, one batch).

Uses the exact training batch generator of train_prover_ac2.py (stage-1 supervised: n in [nmin, nmax], bs 256)
and torch's FlopCounterMode (counts matmul / attention FLOPs; elementwise ops and the optimiser are excluded).
Both arms see the identical batch at a given step of a given seed, so the per-step ratio is the compute ratio.
Output: /tmp/lvr-spongn/q1c/flops.json
"""
import json, random, sys, os
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
sys.path.insert(0, os.path.dirname(__file__))
import torch
from torch.utils.flop_counter import FlopCounterMode
import train_prover_ac2 as T

ARCHS = {"GR2M": dict(d=192, h=6, ffn=880, nb=4), "GR5M": dict(d=320, h=8, ffn=1280, nb=4),
         "GRdeep10": dict(d=192, h=6, ffn=880, nb=10)}
K = int(sys.argv[1]) if len(sys.argv) > 1 else 48
torch.set_num_threads(8)
out = {}
batches = []
for seed in (17, 18, 19):
    rng = random.Random(seed)
    for i in range(1, K // 3 + 1):
        batches.append(T.gen_batch((seed * 100003 + i, rng.randint(4, 6), 256, 6, "GR")))
for name, a in ARCHS.items():
    torch.manual_seed(0)
    m = T.Net("GR", d=a["d"], h=a["h"], ffn=a["ffn"], r=6, nb=a["nb"])
    n_params = sum(p.numel() for p in m.parameters())
    fl = []
    for exs in batches:
        b = T.collate(exs, "GR", torch.device("cpu"))
        with FlopCounterMode(display=False) as fc:
            lp = torch.log_softmax(m(b), -1)
            loss = -torch.logsumexp(lp.masked_fill(~b["opt"], float("-inf")), -1).mean()
            loss.backward()
        m.zero_grad(); fl.append(fc.get_total_flops())
    out[name] = {"n_params": n_params, "flops_per_step_mean": sum(fl) / len(fl), "flops_per_step_min": min(fl),
                 "flops_per_step_max": max(fl), "n_batches": len(fl)}
    print(name, out[name], flush=True)
r = out["GR5M"]["flops_per_step_mean"] / out["GR2M"]["flops_per_step_mean"]
out["ratio_GR5M_over_GR2M"] = r
out["ratio_GRdeep10_over_GR2M"] = out["GRdeep10"]["flops_per_step_mean"] / out["GR2M"]["flops_per_step_mean"]
json.dump(out, open("/tmp/lvr-spongn/q1c/flops.json", "w"), indent=1)
print("ratio GR5M/GR2M", r)
