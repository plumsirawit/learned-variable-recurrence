"""Model families: untied U / teacher T, Gate I, Gate II, Gate III.

All share: token embedding + fixed sinusoidal positions, encoder E (1 block),
decoder D (1 block + final LayerNorm + linear readout on the 8 query slots).
Pre-norm LayerNorm blocks, bidirectional SDPA attention, FFN GELU, no dropout.
Recurrent maps take no step information: each application is literally the same function.

Schedules are int tensors [B, n_nodes] with values in 1..K_node.
Gate I   nodes: (R1,)                     K = (8,)      R1 = stack of 2 blocks
Gate II  nodes: (R1, R2)                  K = (8, 8)    1 block each, sequential
Gate III nodes: (root R1, leaf R2, leaf R3) K = (6, 5, 5) 1 block each, merge L1
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from .data import N_QUERY, NUM_CLASSES, PAD, QUERY_START, SEQ_LEN, VOCAB_SIZE


def sinusoidal(L: int, d: int) -> torch.Tensor:
    pos = torch.arange(L).float()[:, None]
    i = torch.arange(0, d, 2).float()
    ang = pos / (10000 ** (i / d))
    pe = torch.zeros(L, d)
    pe[:, 0::2], pe[:, 1::2] = torch.sin(ang), torch.cos(ang)
    return pe


POS_MODE = "sin"   # set by build(): "sin" (v1: absolute sinusoidal added to embeddings) or "rope"


def rope_tables(L: int, dh: int):
    inv = 1.0 / (10000 ** (torch.arange(0, dh, 2).float() / dh))
    ang = torch.arange(L).float()[:, None] * inv[None]
    return torch.cos(ang), torch.sin(ang)            # [L, dh/2]


def apply_rope(x, cos, sin):
    x1, x2 = x[..., 0::2], x[..., 1::2]
    out = torch.stack([x1 * cos - x2 * sin, x1 * sin + x2 * cos], -1)
    return out.flatten(-2)


class Block(nn.Module):
    def __init__(self, d: int, n_heads: int, ffn: int):
        super().__init__()
        self.d, self.h, self.ffn = d, n_heads, ffn
        self.rope = POS_MODE == "rope"
        if self.rope:
            c, s_ = rope_tables(SEQ_LEN, d // n_heads)
            self.register_buffer("rcos", c, persistent=False)
            self.register_buffer("rsin", s_, persistent=False)
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.proj = nn.Linear(d, 3 * d), nn.Linear(d, d)
        self.fc1, self.fc2 = nn.Linear(d, ffn), nn.Linear(ffn, d)

    def forward(self, z: torch.Tensor, attn_mask: torch.Tensor) -> torch.Tensor:
        B, L, d = z.shape
        q, k, v = self.qkv(self.ln1(z)).view(B, L, 3, self.h, d // self.h).permute(2, 0, 3, 1, 4)
        if self.rope:
            pos = getattr(self, "pos_ids", None)     # optional explicit positions (trimmed sequences, v2-C)
            if pos is None:
                c, s_ = self.rcos[:L].to(q.dtype), self.rsin[:L].to(q.dtype)
            else:
                c, s_ = self.rcos[pos].to(q.dtype), self.rsin[pos].to(q.dtype)
            q, k = apply_rope(q, c, s_), apply_rope(k, c, s_)
        a = F.scaled_dot_product_attention(q, k, v, attn_mask=attn_mask)
        z = z + self.proj(a.transpose(1, 2).reshape(B, L, d))
        return z + self.fc2(F.gelu(self.fc1(self.ln2(z))))


class Stack(nn.Module):
    def __init__(self, n: int, d: int, h: int, ffn: int):
        super().__init__()
        self.blocks = nn.ModuleList(Block(d, h, ffn) for _ in range(n))

    def forward(self, z, m):
        for b in self.blocks:
            z = b(z, m)
        return z


class DepthHead(nn.Module):
    """Upfront categorical depth predictor: sees masked mean of non-pad tokens and the
    pooled query-slot features of its node input (no decoded outputs, no labels)."""

    def __init__(self, d: int, K: int):
        super().__init__()
        self.ln = nn.LayerNorm(2 * d)
        self.fc1, self.fc2 = nn.Linear(2 * d, d // 2), nn.Linear(d // 2, K)

    def forward(self, z: torch.Tensor, keep: torch.Tensor) -> torch.Tensor:
        w = keep.float()[..., None]
        tok = (z * w).sum(1) / w.sum(1).clamp_min(1)
        qry = z[:, QUERY_START:].mean(1)
        return self.fc2(F.gelu(self.fc1(self.ln(torch.cat([tok, qry], -1)))))


class Base(nn.Module):
    family = "base"
    node_K: tuple[int, ...] = ()

    def __init__(self, d: int, n_heads: int, ffn: int):
        super().__init__()
        self.d, self.n_heads, self.ffn = d, n_heads, ffn
        self.emb = nn.Embedding(VOCAB_SIZE, d)
        self.register_buffer("pe", sinusoidal(SEQ_LEN, d), persistent=False)
        self.enc = Block(d, n_heads, ffn)
        self.dec = Block(d, n_heads, ffn)
        self.ln_f = nn.LayerNorm(d)
        self.readout = nn.Linear(d, NUM_CLASSES)
        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.trunc_normal_(m.weight, std=0.02)
            if getattr(m, "bias", None) is not None:
                nn.init.zeros_(m.bias)

    # --- shared pieces ---
    def encode(self, x):
        keep = x != PAD
        mask = keep[:, None, None, :]
        h = self.emb(x) if self.enc.rope else self.emb(x) + self.pe
        z = self.enc(h, mask)
        return z, keep, mask

    def decode(self, z, mask):
        z = self.ln_f(self.dec(z, mask))
        return self.readout(z[:, QUERY_START:QUERY_START + N_QUERY])   # [B, 8, C]

    def n_params(self) -> int:
        return sum(p.numel() for p in self.parameters())


# ---------------- untied baseline / teacher ----------------
class Untied(Base):
    family = "untied"

    def __init__(self, d, n_heads, ffn, n_core: int):
        super().__init__(d, n_heads, ffn)
        self.core = Stack(n_core, d, n_heads, ffn)
        self.apply(self._init)

    def forward(self, x):
        z, keep, m = self.encode(x)
        return self.decode(self.core(z, m), m)


def _repeat(R, z, m, k: torch.Tensor, compact: bool = True):
    """Apply R k[b] times to example b (k >= 0).  compact=True runs only active examples
    each iteration (hard grouped execution); compact=False is the masked dense reference."""
    kmax = int(k.max()) if k.numel() else 0
    for t in range(kmax):
        act = k > t
        if compact:
            if bool(act.all()):
                z = R(z, m)
            else:
                idx = act.nonzero(as_tuple=True)[0]
                z = z.index_copy(0, idx, R(z[idx], m[idx]))
        else:
            z = torch.where(act[:, None, None], R(z, m), z)
    return z


class GateI(Base):
    family = "gate1"
    node_K = (8,)

    def __init__(self, d, n_heads, ffn, core_blocks: int = 2):
        super().__init__(d, n_heads, ffn)
        self.R = Stack(core_blocks, d, n_heads, ffn)
        self.H = nn.ModuleList([DepthHead(d, 8)])
        self.apply(self._init)

    def forward_at_depth(self, x, k: int):
        z, keep, m = self.encode(x)
        for _ in range(k):
            z = self.R(z, m)
        return self.decode(z, m)

    def trajectory_logits(self, x, K: int = 8):
        """Decoded logits after each of 1..K applications plus head logits on z0."""
        z, keep, m = self.encode(x)
        hl = self.H[0](z, keep)
        outs = []
        for _ in range(K):
            z = self.R(z, m)
            outs.append(self.decode(z, m))
        return torch.stack(outs, 1), hl        # [B, K, 8, C], [B, K]

    def head_logits_and_run(self, x, policy, compact=True):
        """policy(node_index, logits) -> k (1-based LongTensor). Returns out, sched, logits."""
        z, keep, m = self.encode(x)
        hl = self.H[0](z, keep)
        k = policy(0, hl)
        z = _repeat(self.R, z, m, k, compact)
        return self.decode(z, m), k[:, None], [hl]

    def run_schedule(self, x, sched, compact=True):
        z, keep, m = self.encode(x)
        return self.decode(_repeat(self.R, z, m, sched[:, 0], compact), m)


class GateII(Base):
    family = "gate2"
    node_K = (8, 8)

    def __init__(self, d, n_heads, ffn, n_stages: int = 2, K: int = 8):
        super().__init__(d, n_heads, ffn)
        self.node_K = (K,) * n_stages
        self.R = nn.ModuleList(Stack(1, d, n_heads, ffn) for _ in range(n_stages))
        self.H = nn.ModuleList(DepthHead(d, K) for _ in range(n_stages))
        self.apply(self._init)

    def head_logits_and_run(self, x, policy, compact=True):
        z, keep, m = self.encode(x)
        ks, logits = [], []
        for i, R in enumerate(self.R):
            hl = self.H[i](z, keep)              # sees actual output of previous stage
            k = policy(i, hl)
            z = _repeat(R, z, m, k, compact)
            ks.append(k); logits.append(hl)
        return self.decode(z, m), torch.stack(ks, 1), logits

    def run_schedule(self, x, sched, compact=True):
        z, keep, m = self.encode(x)
        for i, R in enumerate(self.R):
            z = _repeat(R, z, m, sched[:, i], compact)
        return self.decode(z, m)


class Merge(nn.Module):
    """L(a,b) = LayerNorm(W[a;b] + bias + (a+b)/2), tokenwise, ordered."""

    def __init__(self, d: int, mean_only: bool = False):
        super().__init__()
        self.mean_only = mean_only
        self.W = None if mean_only else nn.Linear(2 * d, d)
        self.ln = nn.LayerNorm(d)

    def forward(self, a, b):
        y = (a + b) / 2
        if self.W is not None:
            y = y + self.W(torch.cat([a, b], -1))
        return self.ln(y)


class GateIII(Base):
    family = "gate3"
    node_K = (6, 5, 5)          # root, leaf 2, leaf 3

    def __init__(self, d, n_heads, ffn, mean_merge: bool = False):
        super().__init__(d, n_heads, ffn)
        self.R = nn.ModuleList(Stack(1, d, n_heads, ffn) for _ in range(3))
        self.H = nn.ModuleList(DepthHead(d, K) for K in self.node_K)
        self.L = Merge(d, mean_only=mean_merge)
        self.apply(self._init)

    def head_logits_and_run(self, x, policy, compact=True):
        z, keep, m = self.encode(x)
        logits = [self.H[i](z, keep) for i in range(3)]   # every head sees its node input = z
        ks = [policy(i, logits[i]) for i in range(3)]
        out = self._tree(z, m, ks, compact)
        return self.decode(out, m), torch.stack(ks, 1), logits

    def _tree(self, z, m, ks, compact):
        a = _repeat(self.R[1], z, m, ks[1], compact)      # sequential branch execution
        b = _repeat(self.R[2], z, m, ks[2], compact)
        return _repeat(self.R[0], self.L(a, b), m, ks[0], compact)

    def run_schedule(self, x, sched, compact=True):
        z, keep, m = self.encode(x)
        return self.decode(self._tree(z, m, [sched[:, i] for i in range(3)], compact), m)


# ---------------- construction / sizing ----------------
def build(cfg: dict) -> Base:
    global POS_MODE
    POS_MODE = cfg.get("pos", "sin")
    fam, d, ffn = cfg["family"], cfg["d"], cfg["ffn"]
    h = cfg.get("n_heads", max(1, d // 32))
    if fam == "untied":
        return Untied(d, h, ffn, cfg["n_core"])
    if fam == "gate1":
        return GateI(d, h, ffn, cfg.get("core_blocks", 2))
    if fam == "gate2":
        return GateII(d, h, ffn, cfg.get("n_stages", 2))
    if fam == "gate3":
        return GateIII(d, h, ffn, cfg.get("mean_merge", False))
    raise ValueError(fam)


def legal_schedules(model) -> list[tuple[int, ...]]:
    import itertools
    return list(itertools.product(*[range(1, K + 1) for K in model.node_K]))


def head_param_count(model) -> int:
    return sum(p.numel() for p in getattr(model, "H", nn.ModuleList()).parameters())


def block_macs(L: int, d: int, ffn: int) -> float:
    """Forward MACs for one block at sequence length L (spec section 8 + norms)."""
    return 4 * L * d * d + 2 * L * d * ffn + 2 * L * L * d


def fwd_flops(model: Base, sched: torch.Tensor | None = None, L: int = SEQ_LEN) -> torch.Tensor | float:
    """Logical forward FLOPs per example (=2*MACs) at fixed padded L.
    sched: [B, n_nodes] for recurrent models; returns tensor [B] (or float for untied)."""
    d, f = model.d, model.ffn
    blk = block_macs(L, d, f)
    base = 2 * blk + N_QUERY * d * NUM_CLASSES                    # E, D, readout
    head = sum(2 * d * (d // 2) + (d // 2) * K for K in model.node_K)
    if isinstance(model, Untied):
        return 2.0 * (base + len(model.core.blocks) * blk)
    assert sched is not None
    s = sched.double()
    if isinstance(model, GateI):
        core = s[:, 0] * len(model.R.blocks) * blk
    elif isinstance(model, GateII):
        core = s.sum(1) * blk
    else:
        merge = 0 if model.L.W is None else L * 2 * d * d
        core = s.sum(1) * blk + merge
    return 2.0 * (base + head + core)


def ref_block_flops(d: int = 192, L: int = SEQ_LEN) -> float:
    return 2.0 * block_macs(L, d, 4 * d)
