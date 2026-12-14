#!/usr/bin/env python3
"""v2-D2c runner: generalisation of goal-conditioned rewriting (braid monoid B+_4) to larger objects.

Representation: one token per position i carrying the aligned pair (u_i, t_i) (9 pair types), plus g learned
global tokens for the +g arms. Policy head (structured action): 2 logits per position (commute at i, braid at i)
+ HALT (from a mean-pooled summary); softmax over 2n + 1. Loss: set-valued, -log sum_{a in optimal(u)} pi(a)
(HALT optimal iff u = t). Arms (spec "arm"):
  Grope   global attention, RoPE positions (as D2a, but aligned pairs)
  Grb     global attention, clipped relative-position bias (offsets beyond +-K share one bias)
  L<w>    band attention |i - j| <= w with relative bias (size-invariant by construction)
  L<w>g<g> band attention + g global tokens (all tokens <-> globals; bias per (head, edge type))
  MPn     message passing: band w = 1, encoder block, 2-block shared core x r rounds, decoder; r = n (scales with size)
  MP<r>   the same with a fixed number of rounds r
All arms have 4 distinct blocks (d 192, 6 heads, FFN 880; ~1.95M params). Optional spec "d", "ffn" for the
~5M check. Evaluation per (n, d): act, opt, solve (greedy), and beam<W>_opt (beam over summed log-probs; success
= some beam reaches t within d steps). Test sets are cached on disk (shared across runs):
/tmp/lvr-spongn/v2d_cache/d2c_<tag>_n<n>_d<d>_<cnt>.pkl
Usage: train_v2d2c.py '<json spec>'  spec: name, seed, arm, steps, [device, vram_frac, threads, eval, n_test,
       beam, pilot, eval_every]"""
import json
import math
import os
import pickle
import random
import sys
import time
from pathlib import Path

SPEC = json.loads(sys.argv[1])
if SPEC.get("device", "cpu") == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import bench_v2d2 as B  # noqa: E402
from lvr import models as M  # noqa: E402

G = B.K - 1
TEST_SEED, N_TEST = 20261217, 500
ROOT = Path("/tmp/lvr-spongn")
CACHE = ROOT / "v2d_cache"
EVAL = [[12, 4], [12, 6], [12, 10], [12, 16], [16, 6], [24, 4], [24, 6], [32, 4], [32, 6], [48, 4], [48, 6]]


class RBlock(nn.Module):
    """Pre-LN transformer block with an additive attention bias (relative offsets / edge types) or RoPE."""

    def __init__(self, d, h, ffn, rope=False):
        super().__init__()
        self.h, self.rope = h, rope
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.proj = nn.Linear(d, 3 * d), nn.Linear(d, d)
        self.fc1, self.fc2 = nn.Linear(d, ffn), nn.Linear(ffn, d)
        if rope:
            c, s_ = M.rope_tables(256, d // h)
            self.register_buffer("rcos", c, persistent=False)
            self.register_buffer("rsin", s_, persistent=False)

    def forward(self, z, bias):
        Bsz, L, d = z.shape
        q, k, v = self.qkv(self.ln1(z)).view(Bsz, L, 3, self.h, d // self.h).permute(2, 0, 3, 1, 4)
        if self.rope:
            c, s_ = self.rcos[:L].to(q.dtype), self.rsin[:L].to(q.dtype)
            q, k = M.apply_rope(q, c, s_), M.apply_rope(k, c, s_)
        a = F.scaled_dot_product_attention(q, k, v, attn_mask=bias)
        z = z + self.proj(a.transpose(1, 2).reshape(Bsz, L, d))
        return z + self.fc2(F.gelu(self.fc1(self.ln2(z))))


class Net(nn.Module):
    def __init__(self, arm, d=192, h=6, ffn=880, K=8):
        super().__init__()
        self.arm, self.h, self.K = arm, h, K
        self.mp = arm.startswith("MP")
        if arm == "Grope":
            self.w, self.g = None, 0
        elif arm == "Grb":
            self.w, self.g = None, 0
        elif self.mp:
            self.w, self.g = 1, 0
            self.r = None if arm == "MPn" else int(arm[2:])
        else:                                           # L<w> or L<w>g<g>
            body = arm[1:]
            if "g" in body:
                w, g = body.split("g")
                self.w, self.g = int(w), int(g)
            else:
                self.w, self.g = int(body), 0
        self.emb = nn.Embedding(G * G, d)
        nn.init.trunc_normal_(self.emb.weight, std=0.02)
        if self.g:
            self.glob = nn.Parameter(torch.randn(self.g, d) * 0.02)
        self.blocks = nn.ModuleList(RBlock(d, h, ffn, rope=arm == "Grope") for _ in range(4))
        nrel = 2 * K + 1
        self.relb = nn.Parameter(torch.zeros(len(self.blocks), h, nrel))      # per block, head, clipped offset
        self.edgeb = nn.Parameter(torch.zeros(len(self.blocks), h, 3))        # seq->glob, glob->seq, glob->glob
        self.ln = nn.LayerNorm(d)
        self.tok = nn.Linear(d, 2)
        self.halt = nn.Linear(d, 1)
        self._mcache = {}

    def bias(self, n, bi, dev):
        """[1, h, L, L] float bias for block index bi."""
        key = (n, dev)
        if key not in self._mcache:
            i = torch.arange(n, device=dev)
            off = i[None, :] - i[:, None]                                    # j - i
            idx = off.clamp(-self.K, self.K) + self.K
            allow = torch.ones(n, n, dtype=torch.bool, device=dev) if self.w is None else off.abs() <= self.w
            self._mcache[key] = (idx, allow)
        idx, allow = self._mcache[key]
        if self.arm == "Grope":
            return None
        b = self.relb[bi][:, idx]                                            # [h, n, n]
        b = b.masked_fill(~allow[None], float("-inf"))
        if self.g:
            L = n + self.g
            full = torch.zeros(self.h, L, L, device=dev, dtype=b.dtype)
            full[:, :n, :n] = b
            full[:, :n, n:] = self.edgeb[bi][:, 0, None, None]
            full[:, n:, :n] = self.edgeb[bi][:, 1, None, None]
            full[:, n:, n:] = self.edgeb[bi][:, 2, None, None]
            b = full
        return b[None]

    def forward(self, x, n, rounds=None):
        z = self.emb(x)                                                       # x: [B, n] pair ids
        if self.g:
            z = torch.cat([z, self.glob[None].expand(len(x), -1, -1)], 1)
        dev = x.device
        if self.mp:
            enc, c1, c2, dec = self.blocks
            z = enc(z, self.bias(n, 0, dev))
            b1, b2 = self.bias(n, 1, dev), self.bias(n, 2, dev)
            for _ in range(rounds or self.r or n):
                z = c2(c1(z, b1), b2)
            z = dec(z, self.bias(n, 3, dev))
        else:
            for bi, blk in enumerate(self.blocks):
                z = blk(z, self.bias(n, bi, dev))
        z = self.ln(z)
        tok = self.tok(z[:, :n]).reshape(len(x), 2 * n)
        halt = self.halt(z.mean(1))
        return torch.cat([tok, halt], -1)

    def block_apps(self, n):
        return 2 + 2 * (self.r or n) if self.mp else len(self.blocks)


def make_set(tag, n, d, cnt, seed):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"d2c_{tag}_n{n}_d{d}_{cnt}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    er, items = random.Random(seed), []
    while len(items) < cnt:
        r = B.sample_pair(er, n, d)
        if r is not None:
            u, t, dist = r
            items.append((u, t, frozenset(v for _, v in B.optimal(u, dist))))   # optimal next words only
    tmp = f.with_suffix(f".tmp{os.getpid()}")
    pickle.dump(items, open(tmp, "wb")); tmp.rename(f)
    return items


def main():
    spec = SPEC
    seed, steps, arm = spec["seed"], spec.get("steps", 8000), spec["arm"]
    nmin, nmax, dmax, bs = spec.get("nmin", 8), spec.get("nmax", 12), spec.get("dmax", 6), spec.get("bs", 256)
    dev = torch.device(spec.get("device", "cpu"))
    torch.set_num_threads(spec.get("threads", 8))
    if dev.type == "cuda":
        torch.cuda.set_per_process_memory_fraction(spec.get("vram_frac", 0.10), 0)
    torch.manual_seed(seed); rng = random.Random(seed)
    out = ROOT / "runs_v2d" / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    m = Net(arm, d=spec.get("d", 192), h=spec.get("h", 6), ffn=spec.get("ffn", 880)).to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
    n_params = sum(p.numel() for p in m.parameters())

    def enc(us, ts):
        return torch.tensor([[(a - 1) * G + (b - 1) for a, b in zip(u, t)] for u, t in zip(us, ts)], device=dev)

    def batch():
        n = rng.randint(nmin, nmax)
        us, ts, masks = [], [], []
        while len(us) < bs:
            t = B.rand_word(rng, n)
            dist = B.bfs(t, dmax)
            by = {}
            for w, dd in dist.items():
                by.setdefault(dd, []).append(w)
            for _ in range(32):
                d = rng.randint(0, dmax)
                if d not in by:
                    continue
                u = rng.choice(by[d])
                mk = [False] * (2 * n + 1)
                if d == 0:
                    mk[2 * n] = True
                else:
                    for a, _ in B.optimal(u, dist):
                        mk[a] = True
                us.append(u); ts.append(t); masks.append(mk)
        return n, enc(us[:bs], ts[:bs]), torch.tensor(masks[:bs], device=dev)

    def loss_fn(n, x, mk):
        lp = torch.log_softmax(m(x, n), -1)
        return -torch.logsumexp(lp.masked_fill(~mk, -1e9), -1).mean()

    @torch.no_grad()
    def logp(us, ts, n, rounds=None):
        return torch.log_softmax(m(enc(us, ts), n, rounds), -1)

    def nxt(u, a, n):
        return "HALT" if a == 2 * n else B.apply(u, a)

    @torch.no_grad()
    def evaluate(items, n, d, rounds=None):
        cnt = len(items)
        us = [u for u, _, _ in items]; ts = [t for _, t, _ in items]
        a0 = logp(us, ts, n, rounds).argmax(-1).tolist()
        act = 0
        for (u, t, optn), a in zip(items, a0):
            r = nxt(u, a, n)
            act += (r == "HALT") if d == 0 else (r in optn)
        cur, done = list(us), [None] * cnt
        for s in range(2 * d + 5):
            live = [i for i in range(cnt) if done[i] is None]
            if not live:
                break
            aa = logp([cur[i] for i in live], [ts[i] for i in live], n, rounds).argmax(-1).tolist()
            for i, a in zip(live, aa):
                r = nxt(cur[i], a, n)
                if r == "HALT":
                    done[i] = s if cur[i] == ts[i] else -1
                elif r is None:
                    done[i] = -1
                else:
                    cur[i] = r
        res = {"act": act / cnt, "opt": float(np.mean([x_ == d for x_ in done])),
               "solve": float(np.mean([x_ is not None and x_ >= 0 for x_ in done]))}
        for W in spec.get("beam", [4]):                 # batched beam search over actions (legal moves only)
            beams = [[(0.0, u)] for u in us]
            found = [u == t for u, t in zip(us, ts)]
            for _ in range(d):
                flat = [(i, s0, w) for i in range(cnt) if not found[i] for s0, w in beams[i]]
                if not flat:
                    break
                lps = logp([w for _, _, w in flat], [ts[i] for i, _, _ in flat], n, rounds)[:, :2 * n].cpu()
                cand = {}
                for (i, s0, w), row in zip(flat, lps):
                    for a, v_ in B.moves(w):
                        cand.setdefault(i, []).append((s0 + float(row[a]), v_))
                for i, cs in cand.items():
                    cs.sort(key=lambda c: -c[0])
                    seen, nb = set(), []
                    for c in cs:
                        if c[1] not in seen:
                            seen.add(c[1]); nb.append(c)
                        if len(nb) == W:
                            break
                    beams[i] = nb
                    found[i] = any(v_ == ts[i] for _, v_ in nb)
            res[f"beam{W}_opt"] = float(np.mean(found))
        return res

    def run_eval(tag, seed_fn, cnt, rounds_list=(None,)):
        res = {}
        for rounds in rounds_list:
            sfx = "" if rounds is None else f"_r{rounds}"
            for n, d in spec.get("eval", EVAL):
                items = make_set(tag, n, d, cnt, seed_fn(n, d))
                t1 = time.time()
                for k_, v_ in evaluate(items, n, d, rounds).items():
                    res[f"{tag}_n{n}d{d}{sfx}_{k_}"] = round(v_, 4)
                res[f"{tag}_n{n}d{d}{sfx}_ms_per_item"] = round(1000 * (time.time() - t1) / cnt, 3)
        return res

    log = open(out / "log.jsonl", "w"); t0 = time.time(); t_data = 0.0
    rec = {"step": 0}                                    # steps = 0: untrained reference (search with a random prior)
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = 1e-3 * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * st / steps)))
        td = time.time(); bt = batch(); t_data += time.time() - td
        loss = loss_fn(*bt)
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % spec.get("eval_every", 1000) == 0 or st == steps:
            m.eval()
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "s": round(time.time() - t0),
                   "data_s": round(t_data)}
            rec.update(run_eval("dev", lambda n, d: 4242 + 100 * n + d, 128))
            m.train()
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    train_s = round(time.time() - t0)
    torch.save(m.state_dict(), out / "weights.pt")
    m.eval()
    rl = [None] + ([12] if arm == "MPn" else [])         # MPn also evaluated at fixed r = 12 (no scaling)
    if spec.get("pilot"):
        test = run_eval("pilot", lambda n, d: 777 + 100 * n + d, spec.get("n_test", 200), rl)
    else:
        test = run_eval("test", lambda n, d: TEST_SEED * 1000 + 100 * n + d, spec.get("n_test", N_TEST), rl)
    (out / "result.json").write_text(json.dumps({"spec": spec, "final_dev": rec, "test": test, "n_params": n_params,
                                                 "block_apps_n12": m.block_apps(12), "train_s": train_s,
                                                 "device": str(dev)}, indent=1))
    print(json.dumps(test), flush=True)


if __name__ == "__main__":
    main()
