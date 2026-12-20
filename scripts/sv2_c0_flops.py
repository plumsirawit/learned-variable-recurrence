#!/usr/bin/env python3
"""Science v2 C0 cost accounting (C_design §0.2): profiler FLOPs (torch.utils.flop_counter, attention included) per
arm, for a forward pass and forward+backward on a batch of B sequences of length T (CPU, fp32). R is measured at
eval depth r_bar = 3 and at r = 2, 6 (test-time sweep); training FLOPs for R use E[r] under 1 + Poisson(2) capped at 6.
Writes reports/science_v2/c0_flops.json."""
import json, math, sys
from pathlib import Path
import torch
from torch.utils.flop_counter import FlopCounterMode
REPO = Path(__file__).resolve().parent.parent
sys.argv = [sys.argv[0], json.dumps({"name": "flops", "track": "auto", "seed": 1, "device": "cpu"})]
sys.path.insert(0, str(REPO / "scripts"))
import train_tacgen as TG
specs = [json.loads(l) for l in open(REPO / "configs/sv2_c0_tput.jsonl")]
vocab = json.loads((Path("/tmp/lvr-spongn/runs_m4/sv2c0_tput_D4") / "vocab.json").read_text())
B, T = 4, 512
out = {"B": B, "T": T}
lam = 2.0; pr = [math.exp(-lam) * lam ** k / math.factorial(k) for k in range(6)]
er = sum(min(6, 1 + k) * p for k, p in enumerate(pr)) + 6 * (1 - sum(pr))
out["R_train_E_r"] = er
for sp in specs:
    a = sp["name"].split("_")[-1]
    m = TG.model_from_spec(sp, len(vocab) + 4, vocab)
    ids = torch.randint(5, len(vocab), (B, T)); ids[:, 300] = TG.SEP
    rs = [None] if not m.loop else [2, 3, 6]
    for r in rs:
        if r: m.r_eval = m.r_now = r
        m.eval()
        with torch.no_grad(), FlopCounterMode(display=False) as fc:
            m(ids)
        fwd = fc.get_total_flops() / (B * T)
        m.train()
        with FlopCounterMode(display=False) as fc:
            m(ids).float().sum().backward()
        tr = fc.get_total_flops() / (B * T)
        key = a if not r else f"{a}_r{r}"
        out[key] = {"n_params": sum(p.numel() for p in m.parameters()), "block_apps": m.block_apps(),
                    "fwd_flops_per_token": fwd, "train_flops_per_token": tr}
        print(key, out[key], flush=True)
r2, r3, r6 = (out[f"R_r{r}"]["train_flops_per_token"] for r in (2, 3, 6))
out["R_train_flops_per_token_expected"] = r2 + (er - 2) * (r3 - r2)   # linear in r
(REPO / "reports/science_v2/c0_flops.json").write_text(json.dumps(out, indent=1) + "\n")
