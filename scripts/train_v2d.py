#!/usr/bin/env python3
"""v2-D D1 runner: pancake sorting (n = 9) as goal-conditioned primitive selection, CPU only.

Input: the stack p (values 0..8, top first) followed by a plate token; RoPE positions; no padding.
Output: a pointer over positions 1..8 = the flip k = position + 1 (k = 2..9).
Training (imitation): states at exact distance d ~ U{1..dmax} (BFS labels); loss = -log sum_{k in opt(p)} pi(k).
Arms (spec "arm"):
  S<B>  untied stack of B blocks (S4 ~ 2.0M params, S14 ~ 6.8M)
  L<T>  encoder block, a 2-block core applied T times (shared weights), decoder block (~2.0M for any T);
        spec "T_test" (list) evaluates the trained loop at other iteration counts.
Evaluation per distance d (dev: Random(4242 + d), 256 items; test: Random(TEST_SEED * 100 + d), N_TEST items):
  act  - argmax action is optimal;
  opt  - greedy rollout reaches the identity in exactly d flips;
  solve - greedy rollout reaches the identity within 2d flips;
  beam<W>_opt - beam search (sum of log-probs, width W) finds a d-flip solution.
Usage: train_v2d.py '<json spec>'  spec: name, seed, arm, steps, [dmax=6, threads=8, beam=[4], T_test, n_test]"""
import json
import os
import random
import sys
import time
from pathlib import Path

if json.loads(sys.argv[1]).get("device", "cpu") == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""          # CPU jobs must not create a CUDA context (shared GPU)
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import bench_v2d as B  # noqa: E402
from lvr import models as M  # noqa: E402

N = 9
L = N + 1
TEST_SEED, N_TEST = 20261215, 1000
ROOT = Path("/tmp/lvr-spongn")


class Policy(nn.Module):
    def __init__(self, arm: str, d=192, h=6, ffn=880):
        super().__init__()
        M.POS_MODE = "rope"
        self.loop = arm.startswith("L")
        nb = 4 if self.loop else int(arm[1:])
        self.T = int(arm[1:]) if self.loop else None
        self.emb = nn.Embedding(N + 1, d)
        nn.init.trunc_normal_(self.emb.weight, std=0.02)
        self.blocks = nn.ModuleList(M.Block(d, h, ffn) for _ in range(nb))
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, 1)
        self.mask = torch.ones(1, 1, L, L, dtype=torch.bool)

    def forward(self, x, T=None):
        z = self.emb(x)
        if self.loop:
            enc, c1, c2, dec = self.blocks
            z = enc(z, self.mask)
            for _ in range(T or self.T):
                z = c2(c1(z, self.mask), self.mask)
            z = dec(z, self.mask)
        else:
            for b in self.blocks:
                z = b(z, self.mask)
        return self.head(self.ln(z))[:, 1:N, 0]          # logits for k = 2..N (positions 1..N-1)

    def block_apps(self, T=None):
        return 2 + 2 * (T or self.T) if self.loop else len(self.blocks)


def enc(ps):
    return torch.tensor([list(p) + [N] for p in ps])


def main():
    spec = json.loads(sys.argv[1])
    seed, steps, arm = spec["seed"], spec.get("steps", 3000), spec["arm"]
    dmax = spec.get("dmax", 6)
    torch.set_num_threads(spec.get("threads", 8))
    torch.manual_seed(seed); rng = random.Random(seed)
    out = ROOT / "runs_v2d" / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    dist = B.distances(N)
    by_d = {}
    for p, dd in dist.items():
        by_d.setdefault(dd, []).append(p)
    opt_mask = lambda ps: torch.tensor([[dist[B.flip(p, k)] == dist[p] - 1 for k in range(2, N + 1)] for p in ps])
    m = Policy(arm)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
    n_params = sum(p.numel() for p in m.parameters())

    def batch(bs=256):
        ps = [rng.choice(by_d[rng.randint(1, dmax)]) for _ in range(bs)]
        return enc(ps), opt_mask(ps)

    def loss_fn(lg, om):
        lp = torch.log_softmax(lg, -1)
        return -(torch.logsumexp(lp.masked_fill(~om, -1e9), -1)).mean()

    @torch.no_grad()
    def policy_lp(ps, T=None):
        return torch.log_softmax(m(enc(ps), T), -1)

    @torch.no_grad()
    def evaluate(dd, er, cnt, T=None):
        pool = by_d[dd]
        ps = [pool[er.randrange(len(pool))] for _ in range(cnt)]
        lp = policy_lp(ps, T)
        act = opt_mask(ps).gather(1, lp.argmax(-1, keepdim=True)).float().mean()
        cur, steps_, solved = list(ps), [None] * cnt, 0
        ident = tuple(range(N))
        for s in range(2 * dd):
            live = [i for i in range(cnt) if steps_[i] is None]
            if not live:
                break
            a = policy_lp([cur[i] for i in live], T).argmax(-1).tolist()
            for i, k in zip(live, a):
                cur[i] = B.flip(cur[i], k + 2)
                if cur[i] == ident:
                    steps_[i] = s + 1
        r = {"act": float(act), "opt": float(np.mean([s_ == dd for s_ in steps_])),
             "solve": float(np.mean([s_ is not None for s_ in steps_]))}
        for W in spec.get("beam", [4]):                  # beam over d flips; success = some beam reaches the identity
            ok = 0
            for p in ps:
                beam = [(0.0, p)]
                found = p == ident
                for _ in range(dd):
                    if found:
                        break
                    lps = policy_lp([b[1] for b in beam], T)
                    cand = [(s0 + float(lps[j, k]), B.flip(q, k + 2)) for j, (s0, q) in enumerate(beam) for k in range(N - 1)]
                    cand.sort(key=lambda c: -c[0])
                    seen, beam = set(), []
                    for c in cand:
                        if c[1] not in seen:
                            seen.add(c[1]); beam.append(c)
                        if len(beam) == W:
                            break
                    found = any(q == ident for _, q in beam)
                ok += found
            r[f"beam{W}_opt"] = ok / cnt
        return r

    def run_eval(mk, cnt, tag):
        res = {}
        for T in [None] + [t for t in spec.get("T_test", []) if m.loop]:
            sfx = "" if T is None else f"_T{T}"
            for dd in spec.get("eval_ds", [4, 6, 7, 8, 9, 10]):
                t1 = time.time()
                r = evaluate(dd, mk(dd), cnt, T)
                for k_, v_ in r.items():
                    res[f"{tag}_d{dd}{sfx}_{k_}"] = round(v_, 4)
                res[f"{tag}_d{dd}{sfx}_ms_per_item"] = round(1000 * (time.time() - t1) / cnt, 3)
        return res

    log = open(out / "log.jsonl", "w"); t0 = time.time()
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = 1e-3 * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * st / steps)))
        x, om = batch()
        loss = loss_fn(m(x), om)
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % spec.get("eval_every", 500) == 0 or st == steps:
            m.eval()
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "s": round(time.time() - t0)}
            rec.update(run_eval(lambda dd: random.Random(4242 + dd), 256, "dev"))
            m.train()
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    train_s = round(time.time() - t0)
    torch.save(m.state_dict(), out / "weights.pt")
    m.eval()
    test = run_eval(lambda dd: random.Random(TEST_SEED * 100 + dd), spec.get("n_test", N_TEST), "test")
    (out / "result.json").write_text(json.dumps({"spec": spec, "final_dev": rec, "test": test, "n_params": n_params,
                                                 "block_apps": m.block_apps(), "train_s": train_s}, indent=1))
    print(json.dumps(test), flush=True)


if __name__ == "__main__":
    main()
