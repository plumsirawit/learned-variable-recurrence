"""Programme S stage 2 models: D (untied stack), R-LN (weight-tied core with LN_c) and E (R-LN with a
state-conditioned low-rank hypernetwork, Programme D family E: W[t] = W0 + U diag(g[t]) V^T, g[t] = MLP(pool(H[t]))).

Input: [CLS] cur goal, RoPE positions 0, 1..n, 1..n (cur and goal aligned), segment embedding; bidirectional
attention (the whole proof state is the input; nothing is generated autoregressively, so pooling leaks nothing).
Heads: type (CLS: PRIM / SUBGOAL), pointer (2 per cur position: commute / braid at p), word (G per cur position:
the stated subgoal word, same length as cur).

Geometry: d 192, 6 heads, FFN 768.
  D8: 8 untied blocks (FLOP match for R-LN / E: 8 block applications).  D4: 4 untied blocks (parameter match).
  R-LN: prelude 1 + core 2 shared blocks x T (=3) + coda 1, H <- LN_c(core(H)) after each pass.
  E: R-LN plus, for each of the 8 core matrices, U (out x rho) and V (in x rho), and one MLP
     g = W2 gelu(W1 LN_g(mean_pos H[t])) with W2 = 0 at init, so g == 0 and E == R-LN exactly at init."""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

G = 4


def rope_tables(L, dh):
    inv = 1.0 / (10000 ** (torch.arange(0, dh, 2).float() / dh))
    f = torch.outer(torch.arange(L).float(), inv)
    return torch.cos(f), torch.sin(f)


def apply_rope(x, c, s):
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)


class Lin(nn.Linear):
    """Linear layer with optional per-sample low-rank modulation: y = x W0^T + b + ((x V) * g) U^T."""

    def __init__(self, i, o, rho=0):
        super().__init__(i, o)
        self.rho = rho
        if rho:
            self.U = nn.Parameter(torch.randn(o, rho) * 0.02)
            self.V = nn.Parameter(torch.randn(i, rho) / math.sqrt(i))

    def forward(self, x, g=None):
        y = F.linear(x, self.weight, self.bias)
        if g is not None:
            y = y + ((x @ self.V) * g[:, None, :]) @ self.U.t()
        return y


class Block(nn.Module):
    def __init__(self, d, h, f, rho=0):
        super().__init__()
        self.h = h
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.proj = Lin(d, 3 * d, rho), Lin(d, d, rho)
        self.fc1, self.fc2 = Lin(d, f, rho), Lin(f, d, rho)

    def mats(self):
        return [self.qkv, self.proj, self.fc1, self.fc2]

    def forward(self, z, cs, gs=(None, None, None, None)):
        B_, L, d = z.shape
        q, k, v = self.qkv(self.ln1(z), gs[0]).view(B_, L, 3, self.h, d // self.h).permute(2, 0, 3, 1, 4)
        c, s = cs
        q, k = apply_rope(q, c, s), apply_rope(k, c, s)
        a = F.scaled_dot_product_attention(q, k, v)
        z = z + self.proj(a.transpose(1, 2).reshape(B_, L, d), gs[1])
        return z + self.fc2(F.gelu(self.fc1(self.ln2(z), gs[2])), gs[3])


class Net(nn.Module):
    def __init__(self, arch, d=192, h=6, f=768, T=3, rho=8, g_hidden=64, nmax=16):
        super().__init__()
        self.arch, self.T = arch, T
        self.emb = nn.Embedding(G + 1, d)
        self.seg = nn.Embedding(3, d)
        c, s = rope_tables(nmax + 1, d // h)
        self.register_buffer("rc", c, persistent=False)
        self.register_buffer("rs", s, persistent=False)
        if arch in ("D8", "D4"):
            self.blocks = nn.ModuleList(Block(d, h, f) for _ in range(int(arch[1:])))
        elif arch in ("RLN", "E"):
            r = rho if arch == "E" else 0
            self.pre, self.post = Block(d, h, f), Block(d, h, f)
            self.core = nn.ModuleList(Block(d, h, f, r) for _ in range(2))
            self.lnc = nn.LayerNorm(d)
            if arch == "E":
                self.rho = rho
                self.lng = nn.LayerNorm(d)
                self.g1 = nn.Linear(d, g_hidden)
                self.g2 = nn.Linear(g_hidden, 8 * rho)
                nn.init.zeros_(self.g2.weight); nn.init.zeros_(self.g2.bias)
        else:
            raise ValueError(arch)
        self.lnf = nn.LayerNorm(d)
        self.type_head = nn.Linear(d, 2)
        self.ptr_head = nn.Linear(d, 2)
        self.word_head = nn.Linear(d, G)
        for e in (self.emb, self.seg):
            nn.init.trunc_normal_(e.weight, std=0.02)

    def gvec(self, z):
        g = self.g2(F.gelu(self.g1(self.lng(z.mean(1)))))          # [B, 8 rho]
        return g.view(len(z), 8, self.rho)

    def body(self, x, n, T=None, force_g=None):
        dev = x.device
        pos = torch.cat([torch.zeros(1, dtype=torch.long), torch.arange(1, n + 1), torch.arange(1, n + 1)]).to(dev)
        seg = torch.cat([torch.zeros(1, dtype=torch.long), torch.ones(n, dtype=torch.long),
                         torch.full((n,), 2, dtype=torch.long)]).to(dev)
        z = self.emb(x) + self.seg(seg)[None]
        cs = (self.rc[pos].to(z.dtype), self.rs[pos].to(z.dtype))
        if self.arch in ("D8", "D4"):
            for b in self.blocks:
                z = b(z, cs)
            return self.lnf(z)
        z = self.pre(z, cs)
        for _ in range(T or self.T):
            if self.arch == "E":
                g = self.gvec(z) if force_g is None else force_g
                z = self.core[0](z, cs, [g[:, i] for i in range(4)])
                z = self.core[1](z, cs, [g[:, i] for i in range(4, 8)])
            else:
                z = self.core[1](self.core[0](z, cs), cs)
            z = self.lnc(z)
        return self.lnf(self.post(z, cs))

    def forward(self, x, n, T=None, force_g=None):
        z = self.body(x, n, T, force_g)
        cur = z[:, 1:n + 1]
        return self.type_head(z[:, 0]), self.ptr_head(cur).reshape(len(x), 2 * n), self.word_head(cur)

    def block_apps(self, T=None):
        return len(self.blocks) if self.arch in ("D8", "D4") else 2 + 2 * (T or self.T)


def n_params(m):
    return sum(p.numel() for p in m.parameters())
