#!/usr/bin/env python3
"""Exploratory depth diagnostics for the C0 recurrent family R (owner request, 21 Dec 2026). NOT part of the
preregistered C0 verdict. Development data only; CPU only (the C0 searches keep the GPU alone).

R at depth r = prelude + shared core x r + coda. One forward pass to r_max with the coda (+ final LN and head)
applied after every core iteration gives teacher-forced NLL at every r <= r_max on identical examples; this is
exactly the model's output at test depth r (causal, deterministic, fp32 on CPU).

Outputs per checkpoint (JSON):
  nll_by_r[r]            mean dev NLL per char (same 2,000-example subset as training-time dev NLL; sanity: r = 3
                         reproduces the logged value up to bf16 vs fp32)
  per_example[r]         per-example NLL per char (for strata analysis)
  dyn[t]                 representation change between core iterations t-1 -> t on tactic positions:
                         rel_step = ||h_t - h_{t-1}|| / ||h_{t-1}||, cos(h_t, h_{t-1}), and
                         rel_2step = ||h_t - h_{t-2}|| / ||h_{t-1}|| (oscillation: small 2-step vs 1-step change)
  norm[t]                mean ||h_t|| (drift: growing norm)
  greedy_em[r]           greedy exact match on the trainer's 100-example EM subset (if --greedy; no KV cache, so run
                         it with --device cuda after C0 frees the GPU: ~1e15 FLOP at r = 12 on CPU)
Usage: sv2_r_depth_diag.py RUN_DIR OUT.json [--rmax 12] [--greedy 1,2,3,4,6,8,12] [--threads 24] [--n 2000]
"""
import argparse, gzip, json, math, random, sys, time
from pathlib import Path
import torch
import torch.nn.functional as F

REPO = Path(__file__).resolve().parent.parent
sys.argv_saved = sys.argv; sys.argv = [sys.argv[0]]
sys.path.insert(0, str(REPO / "scripts"))
import train_tacgen as TG
sys.argv = sys.argv_saved

ap = argparse.ArgumentParser()
ap.add_argument("run"); ap.add_argument("out")
ap.add_argument("--rmax", type=int, default=12); ap.add_argument("--greedy", default="")
ap.add_argument("--threads", type=int, default=24); ap.add_argument("--n", type=int, default=2000)
ap.add_argument("--bs", type=int, default=16); ap.add_argument("--device", default="cpu"); ap.add_argument("--em_n", type=int, default=100)
a = ap.parse_args()
torch.set_num_threads(a.threads)
run = Path(a.run)
sp = json.loads((run / "result.json").read_text())["spec"]
assert sp.get("loop"), "R checkpoints only"
TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX)
vocab = json.loads((run / "vocab.json").read_text()); inv = {i: c for c, i in vocab.items()}
m = TG.model_from_spec(sp, len(vocab) + 4, vocab)
m.load_state_dict(torch.load(run / "weights.pt", map_location="cpu")); m.eval()

# Same dev subset as the trainer: dv = load("dev", track); Random(7).sample(dv, 2000); then the 100-example EM subset.
dv = TG.load("dev", sp["track"])
meta = []                                   # (file, decl) aligned with dv (same filters as TG.load, no premises)
with gzip.open(TG.DS / "dev.jsonl.gz", "rt") as f:
    for line in f:
        r = json.loads(line)
        if not r["tactic"].strip() or len(r["tactic"]) > TG.TAC_MAX or not r["goal"].strip():
            continue
        meta.append((r["file"], r["decl"]))
assert len(meta) == len(dv), (len(meta), len(dv))
drng = random.Random(7)
idx = drng.sample(range(len(dv)), min(2000, len(dv)))
em_idx = drng.sample(range(len(dv)), min(100, len(dv)))
if a.em_n > 100:                            # first 100 = the trainer's EM subset; extra examples drawn after it
    em_idx += random.Random(11).sample(sorted(set(range(len(dv))) - set(em_idx)), a.em_n - 100)
idx = idx[:a.n]
exs = [TG.encode(*dv[i], vocab) for i in idx]
chars = [len(dv[i][1]) + 1 for i in idx]

L = m.loop; pre, core, coda = L["pre"], L["core"], L["coda"]
bl = list(m.blocks)
R = a.rmax
nll_sum = {r: [] for r in range(1, R + 1)}
dyn = {t: {"rel_step": 0.0, "cos": 0.0, "rel_2step": 0.0} for t in range(1, R + 1)}
norm = {t: 0.0 for t in range(0, R + 1)}
pre_ln = {t: 0.0 for t in range(1, R + 1)}
ntok = 0
t0 = time.time()
with torch.no_grad():
    for s in range(0, len(exs), a.bs):
        ids, tgt = TG.batchify(exs[s:s + a.bs], torch.device("cpu"))
        on = tgt != -100
        x = m.emb(ids)
        for b in bl[:pre]:
            x = b(x, m.rope)
        hs = [x]
        for t in range(1, R + 1):
            for b in bl[pre:pre + core]:
                x = b(x, m.rope)
            if L.get("ln"):
                pre_ln[t] += float(x[on].norm(dim=-1).sum())          # carried state before the carried LN (descriptive)
                x = m.loop_ln(x)
            hs.append(x)
            y = x
            for b in bl[pre + core:]:
                y = b(y, m.rope)
            lg = m.head(m.ln(y)).float()
            l = F.cross_entropy(lg.view(-1, lg.shape[-1]), tgt.view(-1), ignore_index=-100, reduction="none").view(tgt.shape)
            nll_sum[t].extend((l * on).sum(1).tolist())
        hon = [h[on] for h in hs]                     # (Ntok, d) per iteration, tactic positions only
        ntok += hon[0].shape[0]
        for t in range(0, R + 1):
            norm[t] += float(hon[t].norm(dim=-1).sum())
        for t in range(1, R + 1):
            d1 = (hon[t] - hon[t - 1]).norm(dim=-1); n0 = hon[t - 1].norm(dim=-1).clamp_min(1e-6)
            dyn[t]["rel_step"] += float((d1 / n0).sum())
            dyn[t]["cos"] += float(F.cosine_similarity(hon[t], hon[t - 1], dim=-1).sum())
            if t >= 2:
                dyn[t]["rel_2step"] += float(((hon[t] - hon[t - 2]).norm(dim=-1) / n0).sum())
        if s == 0:
            print(f"first batch {time.time() - t0:.1f}s", flush=True)
for t in dyn:
    for k in dyn[t]:
        dyn[t][k] /= ntok
norm = {t: v / ntok for t, v in norm.items()}
pre_ln = {t: v / ntok for t, v in pre_ln.items()}
per_ex = {r: [v / c for v, c in zip(nll_sum[r], chars)] for r in nll_sum}
nll_by_r = {r: sum(nll_sum[r]) / sum(chars) for r in nll_sum}
out = {"run": str(run), "n": len(exs), "rmax": R, "r_bar": L["r"], "nll_by_r": nll_by_r, "dyn": dyn, "norm": norm, "norm_pre_carried_ln": pre_ln if L.get("ln") else None,
       "per_example": per_ex, "meta": [list(meta[i]) for i in idx], "tac_chars": chars, "train_logged_nll": json.loads((run / "result.json").read_text())["final"]["dev_nll_char"],
       "nll_seconds": round(time.time() - t0)}
print({r: round(v, 4) for r, v in nll_by_r.items()}, f"{time.time() - t0:.0f}s", flush=True)
Path(a.out).write_text(json.dumps(out))          # NLL + dynamics saved before the (expensive) greedy step
if a.greedy:
    em = {}
    goals = [dv[i][0] for i in em_idx]; gold = [dv[i][1] for i in em_idx]
    for r in map(int, a.greedy.split(",")):
        m.r_eval = r; t1 = time.time()
        outs = [o for k in range(0, len(goals), 200) for o in TG.greedy_batch(m.to(a.device), goals[k:k + 200], vocab, inv, torch.device(a.device))]
        em[r] = {"em": sum(o == g for o, g in zip(outs, gold)) / len(gold), "s": round(time.time() - t1),
                 "outs": outs}
        print("greedy r", r, em[r]["em"], em[r]["s"], "s", flush=True)
    out["greedy_em"] = em; out["em_gold"] = gold; out["em_meta"] = [list(meta[i]) for i in em_idx]
Path(a.out).write_text(json.dumps(out))
