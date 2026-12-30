#!/usr/bin/env python3
"""Programme D pilot depth sweep (pilot_prereg.md §3): dev NLL per character at test depth r for r in
{1,2,3,4,6,8,12,16}, on the trainer's own 2,000-example dev subsample (random.Random(7)), plus diagnostics at r = 16
on 200 of those examples: per-pass relative step ||H_t - H_{t-1}|| / ||H_{t-1}||, turning cosine
cos(H_t - H_{t-1}, H_{t-1} - H_{t-2}) and pre-LN norm, on tactic positions; and the learned alpha / gamma.
Usage: pd_depth.py RUN_DIR OUT_JSON [--device cuda]"""
import json, os, random, sys
from pathlib import Path
import torch
import torch.nn.functional as F
sys.argv_s = sys.argv; sys.argv = [sys.argv[0]]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pd_tacgen  # noqa: F401  (registers the pd families)
import train_tacgen as TG
sys.argv = sys.argv_s
run, outp = Path(sys.argv[1]), Path(sys.argv[2]); dev = torch.device(sys.argv[4] if len(sys.argv) > 4 else "cuda")
sp = json.loads((run / "result.json").read_text())["spec"]; vocab = json.loads((run / "vocab.json").read_text())
TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX); V = len(vocab) + 4
m = TG.model_from_spec(sp, V, vocab).to(dev); m.load_state_dict(torch.load(run / "weights.pt", map_location=dev)); m.eval()
dv = TG.load("dev", sp["track"]); dsub = random.Random(7).sample(dv, min(2000, len(dv)))
dev_b = [TG.encode(g, t, vocab) for g, t in dsub][:int(os.environ.get("PD_N", 2000))]   # PD_N: smoke tests only
ND = min(200, len(dev_b))
res = {"run": run.name, "pd": sp.get("pd", "rln"), "nll_by_r": {}}
ac = dict(device_type=dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda")
with torch.no_grad():
    for r in (1, 2, 3, 4, 6, 8, 12, 16):
        m.r_eval = r; tot = n = 0
        for i in range(0, len(dev_b), 64):
            ids, tgt = TG.batchify(dev_b[i:i + 64], dev)
            with torch.autocast(**ac):
                l = F.cross_entropy(m(ids).float().view(-1, V), tgt.view(-1), ignore_index=-100, reduction="sum")
            tot += float(l); n += int((tgt != -100).sum())
        res["nll_by_r"][r] = tot / n
        print(r, round(tot / n, 4), flush=True)
    # diagnostics at r = 16, fp32, on 200 examples: replicate the loop and record the carried state
    a, nb = m.loop["pre"], m.loop["core"]; bl = list(m.blocks); pdf = sp.get("pd")
    rel, turn, norm = [[] for _ in range(16)], [[] for _ in range(16)], [[] for _ in range(16)]
    for i in range(0, ND, 20):
        ids, tgt = TG.batchify(dev_b[i:i + 20], dev); sel = tgt != -100
        x = m.emb(ids)
        for b in bl[:a]: x = b(x, m.rope)
        h0 = x; prev = x; hs = [x]
        for t in range(16):
            y = x + m.gamma * h0 if pdf == "inj" else x
            for b in bl[a:a + nb]: y = b(y, m.rope)
            if pdf == "mom": y = y + m.alpha * (x - prev)
            norm[t].append(float(y[sel].norm(dim=-1).mean()))
            prev = x; x = m.loop_ln(y); hs.append(x)
        for t in range(1, 17):
            d1 = (hs[t] - hs[t - 1])[sel]; rel[t - 1].append(float((d1.norm(dim=-1) / hs[t - 1][sel].norm(dim=-1)).mean()))
            if t >= 2:
                d0 = (hs[t - 1] - hs[t - 2])[sel]; turn[t - 1].append(float(F.cosine_similarity(d1, d0, dim=-1).mean()))
    mean = lambda v: sum(v) / len(v) if v else None
    res["diag_r16"] = {"rel_step": [mean(v) for v in rel], "turn_cos": [mean(v) for v in turn], "preln_norm": [mean(v) for v in norm]}
    if pdf == "mom": res["alpha"] = float(m.alpha)
    if pdf == "inj": res["gamma_mean"] = float(m.gamma.mean()); res["gamma_absmean"] = float(m.gamma.abs().mean())
r3 = res["nll_by_r"][3]
res["D"] = {r: v - r3 for r, v in res["nll_by_r"].items()}
res["primary"] = (res["D"][8] + res["D"][12] + res["D"][16]) / 3
outp.write_text(json.dumps(res, indent=1) + "\n"); print(json.dumps({k: res[k] for k in ("run", "primary")}))
