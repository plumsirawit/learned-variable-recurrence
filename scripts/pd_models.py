#!/usr/bin/env python3
"""Programme D: standalone recurrent-depth decoders (independent of the Programme C reference, train_tacgen.py).

Families (depth recurrence over a causal Transformer core; t indexes recurrent passes, NOT tokens):
  rln   H[t+1] = LN_c(R(H[t]))                                         (baseline; = Science R-LN semantics)
  mom   H[t+1] = LN_c(R(H[t]) + alpha * (H[t] - H[t-1])),  H[-1] = H[0]  (A: second-order momentum)
        alpha: "scalar" (1 param) or "channel" (d params), initialised 0, either sign allowed
  gate  as mom with alpha_t = tanh(w . LN_g(H[t]) + b) per position    (B: state-dependent gate; w = 0, b = 0 at init)
  hist  H[t+1] = LN_c(R(W [H[t]; H[t-1]] + b)),  W = [I, 0] at init      (C: learned order-2 mixing)
  inj   H[t+1] = LN_c(R(H[t] + gamma * H[0])),  gamma = 0 at init (d params) (I: input-injection control)
R = the shared core (core_blocks pre-LN blocks). Prelude P and coda Q as in Science R-LN: H[0] = P(emb).
All operations on the recurrent state are position-wise, so causality is inherited from the causal core.
Option ln0: H[0] = LN_c(P(emb)) (puts H[0] on the same scale as later states; affects mom/gate/hist differences).
"""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class Rope(nn.Module):
    def __init__(s, hd, maxlen=4096):
        super().__init__()
        inv = 1.0 / (10000 ** (torch.arange(0, hd, 2).float() / hd))
        ang = torch.arange(maxlen).float()[:, None] * inv[None]
        s.register_buffer("cos", ang.cos(), persistent=False); s.register_buffer("sin", ang.sin(), persistent=False)

    def forward(s, x):                                   # x: B, H, T, hd
        T = x.shape[-2]; c, sn = s.cos[:T], s.sin[:T]
        x1, x2 = x[..., 0::2], x[..., 1::2]
        return torch.stack((x1 * c - x2 * sn, x1 * sn + x2 * c), -1).flatten(-2)


class Block(nn.Module):
    def __init__(s, d, h, f):
        super().__init__()
        s.ln1, s.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        s.qkv, s.o = nn.Linear(d, 3 * d), nn.Linear(d, d)
        s.f1, s.f2 = nn.Linear(d, f), nn.Linear(f, d); s.h = h

    def forward(s, x, rope):
        B, T, D = x.shape
        q, k, v = s.qkv(s.ln1(x)).view(B, T, 3, s.h, D // s.h).permute(2, 0, 3, 1, 4)
        y = F.scaled_dot_product_attention(rope(q), rope(k), v, is_causal=True)
        x = x + s.o(y.transpose(1, 2).reshape(B, T, D))
        return x + s.f2(F.gelu(s.f1(s.ln2(x))))


class RecLM(nn.Module):
    def __init__(s, V, d=64, h=4, f=256, pre=1, core=2, coda=1, family="rln", alpha="scalar", ln0=False, r=3):
        super().__init__()
        s.family, s.ln0, s.r_eval, s.r_now = family, ln0, r, r
        s.emb = nn.Embedding(V, d); s.rope = Rope(d // h)
        s.pre = nn.ModuleList(Block(d, h, f) for _ in range(pre))
        s.core = nn.ModuleList(Block(d, h, f) for _ in range(core))
        s.coda = nn.ModuleList(Block(d, h, f) for _ in range(coda))
        s.ln_c, s.ln_f = nn.LayerNorm(d), nn.LayerNorm(d)
        s.head = nn.Linear(d, V, bias=False); s.head.weight = s.emb.weight
        if family == "mom":
            s.alpha = nn.Parameter(torch.zeros(1 if alpha == "scalar" else d))
        if family == "gate":
            s.ln_g = nn.LayerNorm(d); s.g = nn.Linear(d, 1)
        if family == "hist":
            s.mix = nn.Linear(2 * d, d)
        if family == "inj":
            s.gamma = nn.Parameter(torch.zeros(d))
        s.apply(s._init)
        if family == "gate":
            nn.init.zeros_(s.g.weight); nn.init.zeros_(s.g.bias)
        if family == "hist":
            with torch.no_grad():
                s.mix.weight.zero_(); s.mix.weight[:, :d] = torch.eye(d); s.mix.bias.zero_()

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, 0, 0.02)
            if getattr(m, "bias", None) is not None:
                nn.init.zeros_(m.bias)

    def core_pass(s, x):
        for b in s.core:
            x = b(x, s.rope)
        return x

    def forward(s, ids, r=None, diag=False):
        r = r or (s.r_now if s.training else s.r_eval)
        x = s.emb(ids)
        for b in s.pre:
            x = b(x, s.rope)
        h = s.ln_c(x) if s.ln0 else x
        h0 = h
        hp = h; D = []
        for t in range(r):
            if s.family == "hist":
                u = s.core_pass(s.mix(torch.cat([h, hp], -1)))
            elif s.family == "inj":
                u = s.core_pass(h + s.gamma * h0)
            else:
                u = s.core_pass(h)
                if s.family == "mom":
                    u = u + s.alpha * (h - hp)
                elif s.family == "gate":
                    u = u + torch.tanh(s.g(s.ln_g(h))) * (h - hp)
            hn = s.ln_c(u)
            if diag:
                D.append({"pre_norm": u.norm(dim=-1).mean().item(), "step": (hn - h).norm(dim=-1).mean().item(),
                          "rel_step": ((hn - h).norm(dim=-1) / h.norm(dim=-1).clamp_min(1e-6)).mean().item(),
                          "cos_prev": F.cosine_similarity(hn, h, dim=-1).mean().item(),
                          "cos_turn": F.cosine_similarity(hn - h, h - hp, dim=-1).mean().item() if t > 0 else None})
            hp, h = h, hn
        x = h
        for b in s.coda:
            x = b(x, s.rope)
        out = s.head(s.ln_f(x))
        return (out, D) if diag else out

    def set_r(s, rng, rbar=3, cap=6):
        lam = rbar - 1; k, p, L = 0, 1.0, math.exp(-lam)
        while True:
            p *= rng.random()
            if p <= L:
                break
            k += 1
        s.r_now = max(1, min(cap, 1 + k))


def n_params(m):
    return sum(p.numel() for p in m.parameters())
