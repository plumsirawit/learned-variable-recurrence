#!/usr/bin/env python3
"""Dense premise retriever (dual encoder, shared weights) for Mathlib premise selection.

- Tokens: the same identifier sub-tokens as the BM25 baseline (scripts/premise_bm25.py). The vocabulary is built
  from train-split goals and the premise corpus (count >= 5).
- Encoder: bidirectional transformer with RoPE and mean pooling. A segment embedding marks goal vs premise.
  Cosine similarity with a learned temperature.
- Training: (goal, labelled theorem) pairs from the train split, InfoNCE with in-batch negatives. Duplicate premises
  in a batch are masked out of the negatives.
- Eval: recall@{1,10,64} over all 278k exported theorems, on the same 3,000 dev records as BM25 (seed 0).
- Output: /tmp/lvr-spongn/premises/<name>/{weights.pt, vocab.json, result.json, corpus_emb.pt}.

Usage: train_retriever.py '{"name": "ret_v0", "steps": 15000}'"""
import gzip
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from premise_bm25 import toks  # noqa: E402
from train_tacgen import Block  # noqa: E402

SPEC = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("{") else {}
P = Path("/tmp/lvr-spongn/premises"); DS = Path("/tmp/lvr-spongn/mathlib_ds")
PAD, UNK, GOAL, PREM = 0, 1, 2, 3
GMAX, PMAX = 256, 96


class Enc(nn.Module):
    def __init__(self, nv, d=256, L=4, h=8, ffn=1024, maxlen=GMAX + 1, causal=False, tied=0):
        """causal: GPT-style causal attention with last-token pooling; tied=R: one block applied R times
        (weight-tied / recurrent encoder), L ignored."""
        super().__init__()
        self.causal, self.tied = causal, tied
        self.emb = nn.Embedding(nv, d)
        self.blocks = nn.ModuleList(Block(d, h, ffn) for _ in range(1 if tied else L))
        self.ln = nn.LayerNorm(d)
        hd = d // h
        inv = 1.0 / (10000 ** (torch.arange(0, hd, 2).float() / hd))
        ang = torch.arange(maxlen).float()[:, None] * inv[None]
        self.register_buffer("cos", ang.cos(), persistent=False)
        self.register_buffer("sin", ang.sin(), persistent=False)
        self.logit_scale = nn.Parameter(torch.tensor(math.log(1 / 0.05)))
        for m in self.modules():
            if isinstance(m, (nn.Linear, nn.Embedding)):
                nn.init.normal_(m.weight, std=0.02)
                if getattr(m, "bias", None) is not None:
                    nn.init.zeros_(m.bias)

    def rope(self, x):
        T = x.shape[-2]
        c, s = self.cos[:T], self.sin[:T]
        x1, x2 = x[..., ::2], x[..., 1::2]
        return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)

    def forward(self, ids):
        keep = ids != PAD
        mask = keep[:, None, None, :]
        if self.causal:
            T = ids.shape[1]
            mask = mask & torch.ones(T, T, dtype=torch.bool, device=ids.device).tril()[None, None]
        x = self.emb(ids)
        for b in (list(self.blocks) * self.tied if self.tied else self.blocks):
            x = b(x, self.rope, mask=mask)
        x = self.ln(x)
        if self.causal:                                  # last real token (right padding)
            last = keep.sum(1) - 1
            return F.normalize(x[torch.arange(x.shape[0], device=x.device), last], dim=-1)
        x = x * keep[..., None]
        return F.normalize(x.sum(1) / keep.sum(1, keepdim=True).clamp(min=1), dim=-1)


def enc_text(s, vocab, seg, maxlen, tail):
    t = [vocab.get(w, UNK) for w in toks(s)]
    t = t[-(maxlen - 1):] if tail else t[:maxlen - 1]
    return [seg] + t


def pad(batch):
    L = max(len(x) for x in batch)
    return torch.tensor([x + [PAD] * (L - len(x)) for x in batch])


def main():
    if (P / "HOLD_Q2").exists():                         # GPU priority hold (Q3 > Q2): exit before touching the run dir
        print("HOLD_Q2 present: not starting"); sys.exit(3)
    sp = SPEC; name = sp.get("name", "ret_v0"); out = P / name; out.mkdir(parents=True, exist_ok=True)
    dev = torch.device(sp.get("device", "cuda")); torch.manual_seed(sp.get("seed", 0))
    C = [d for d in map(json.loads, open(P / sp.get("corpus", "premises.jsonl"))) if d["kind"] == "thm"]
    LS = sp.get("labels", "premises")                    # label files {split}_{LS}.jsonl.gz
    names = [d["name"] for d in C]; idx = {n: i for i, n in enumerate(names)}
    docs = [d["name"] + " " + d["type"] for d in C]
    recs = [json.loads(l) for l in gzip.open(DS / "train.jsonl.gz", "rt")]
    labs = [json.loads(l) for l in gzip.open(DS / f"train_{LS}.jsonl.gz", "rt")]
    pairs = [(r["goal"], idx[n]) for r, L in zip(recs, labs) for n in L["thms"] if n in idx]
    grecs = [(r["goal"], [idx[n] for n in L["thms"] if n in idx]) for r, L in zip(recs, labs)]
    grecs = [x for x in grecs if x[1]]                   # multi-positive sampling unit: one record, all its gold
    # vocabulary
    from collections import Counter
    cnt = Counter()
    for d in docs:
        cnt.update(toks(d))
    for g in {g for g, _ in pairs[::5]}:
        cnt.update(toks(g))
    vocab = {w: i + 4 for i, (w, c) in enumerate(cnt.most_common()) if c >= 5}
    (out / "vocab.json").write_text(json.dumps(vocab))
    print(f"pairs {len(pairs)}, corpus {len(C)}, vocab {len(vocab)}", flush=True)
    doc_ids = [enc_text(d, vocab, PREM, PMAX, False) for d in docs]
    goal_cache = {}

    def genc(g):
        if g not in goal_cache:
            goal_cache[g] = enc_text(g, vocab, GOAL, GMAX, True)
        return goal_cache[g]

    m = Enc(len(vocab) + 4, d=sp.get("d", 256), L=sp.get("L", 4), h=sp.get("h", 8), ffn=sp.get("ffn", 1024),
            causal=sp.get("causal", False), tied=sp.get("tied", 0)).to(dev)
    import accessible
    ACC = accessible.Access(sp.get("corpus", "premises.jsonl"))
    nparams = sum(p.numel() for p in m.parameters())
    print("params", nparams, flush=True)
    opt = torch.optim.AdamW(m.parameters(), lr=sp.get("lr", 5e-4), weight_decay=0.01)
    steps, bs, warm = sp.get("steps", 15000), sp.get("bs", 256), sp.get("warmup", 1000)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(1, s / steps))))
    rng = np.random.default_rng(sp.get("seed", 0))

    def evaluate(n_eval=3000, split="dev", full=False):
        """R@k / any@k / MRR@64 on a fixed seed-0 sample; full=True adds accessibility-filtered metrics."""
        m.eval()
        with torch.no_grad(), torch.autocast(dev.type, dtype=torch.bfloat16):
            E = torch.cat([m(pad(doc_ids[i:i + 2048]).to(dev)).float() for i in range(0, len(doc_ids), 2048)])
            drecs = [json.loads(l) for l in gzip.open(DS / f"{split}.jsonl.gz", "rt")]
            dlabs = [json.loads(l) for l in gzip.open(DS / f"{split}_{LS}.jsonl.gz", "rt")]
            items = [(r, [idx[n] for n in L["thms"] if n in idx]) for r, L in zip(drecs, dlabs)]
            items = [x for x in items if x[1]]
            sel = np.random.default_rng(0).choice(len(items), min(n_eval, len(items)), replace=False)
            K = (1, 10, 64); res = {}
            for tag in (("", "acc_") if full else ("",)):
                rec = {k: [] for k in K}; anyr = {k: [] for k in K}; mrr = []
                for i in range(0, len(sel), 256):
                    chunk = [items[s] for s in sel[i:i + 256]]
                    Q = m(pad([genc(r["goal"]) for r, _ in chunk]).to(dev)).float()
                    top = (Q @ E.T).topk(512 if tag else 64, dim=1).indices.cpu().tolist()
                    for (r, gold), t in zip(chunk, top):
                        if tag:
                            t = [j for j in t if ACC.accessible(r["file"], names[j])]
                        t = t[:64]
                        for k in K:
                            hit = len(set(gold) & set(t[:k])); rec[k].append(hit / len(gold)); anyr[k].append(hit > 0)
                        rk = [p for p, j in enumerate(t) if j in set(gold)]
                        mrr.append(1 / (rk[0] + 1) if rk else 0.0)
                res.update({**{f"{tag}R@{k}": float(np.mean(rec[k])) for k in K},
                            **{f"{tag}Rany@{k}": float(np.mean(anyr[k])) for k in K}, f"{tag}MRR@64": float(np.mean(mrr))})
        m.train()
        return res, E

    log = open(out / "log.jsonl", "a"); t0 = time.time()
    for st in range(1, steps + 1):
        if sp.get("multipos"):
            # multi-positive InfoNCE: sample records; one gold doc per record enters the batch; every in-batch doc
            # that is gold for query i is a positive for i (soft target), never a negative
            b = rng.integers(0, len(grecs), bs)
            G = pad([genc(grecs[i][0]) for i in b]).to(dev)
            pid = [grecs[i][1][rng.integers(len(grecs[i][1]))] for i in b]
            D = pad([doc_ids[p] for p in pid]).to(dev)
            with torch.autocast(dev.type, dtype=torch.bfloat16):
                q, k = m(G).float(), m(D).float()
            logits = m.logit_scale.exp().clamp(max=100) * q @ k.T
            gs = [set(grecs[i][1]) for i in b]
            Pm = torch.tensor([[p in g for p in pid] for g in gs], dtype=torch.float32, device=dev)
            loss = (-(Pm / Pm.sum(1, keepdim=True) * F.log_softmax(logits, 1)).sum(1).mean()
                    - (Pm.T / Pm.T.sum(1, keepdim=True) * F.log_softmax(logits.T, 1)).sum(1).mean()) / 2
        else:
            b = rng.integers(0, len(pairs), bs)
            G = pad([genc(pairs[i][0]) for i in b]).to(dev)
            pid = [pairs[i][1] for i in b]
            D = pad([doc_ids[p] for p in pid]).to(dev)
            with torch.autocast(dev.type, dtype=torch.bfloat16):
                q, k = m(G).float(), m(D).float()
            logits = m.logit_scale.exp().clamp(max=100) * q @ k.T
            same = torch.tensor(pid, device=dev)
            dup = (same[:, None] == same[None, :]) & ~torch.eye(bs, dtype=torch.bool, device=dev)
            logits = logits.masked_fill(dup, -1e4)
            lab = torch.arange(bs, device=dev)
            loss = (F.cross_entropy(logits, lab) + F.cross_entropy(logits.T, lab)) / 2
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); sched.step()
        if st % 500 == 0 or st == steps:
            rec = {"step": st, "loss": round(loss.item(), 4), "s": round(time.time() - t0)}
            if st % sp.get("eval_every", 5000) == 0 or st == steps:
                rec.update(evaluate()[0])
            log.write(json.dumps(rec) + "\n"); log.flush(); print(rec, flush=True)
    res, E = evaluate(full=True)
    test, _ = evaluate(split="test", full=True)
    torch.save(m.state_dict(), out / "weights.pt"); torch.save(E.half().cpu(), out / "corpus_emb.pt")
    (out / "corpus_names.json").write_text(json.dumps(names))
    (out / "result.json").write_text(json.dumps({"spec": sp, "dev": res, "test": test, "n_params": nparams,
                                                 "train_s": round(time.time() - t0)}, indent=1))
    print("final", res)


if __name__ == "__main__":
    main()
