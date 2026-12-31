"""Random-initialized dense decoder for proof completion."""
from dataclasses import dataclass
import math

import torch
from torch import nn
import torch.nn.functional as F


@dataclass(frozen=True)
class Config:
    vocab: int = 259
    width: int = 192
    heads: int = 6
    depth: int = 5
    hidden: int = 512
    context: int = 256


MAX_STUDENT_PARAMETERS = 50_000_000


def parameter_count(c):
    """Tied readout, bias-free linear layers and two norms per block."""
    return c.width * (c.vocab + 1 + c.depth * (4*c.width + 3*c.hidden + 2))


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        d = c.width
        self.heads = c.heads
        self.attention_scale = None
        self.attn_norm = nn.RMSNorm(d, eps=1e-5)
        self.ff_norm = nn.RMSNorm(d, eps=1e-5)
        self.qkv = nn.Linear(d, d*3, bias=False)
        self.proj = nn.Linear(d, d, bias=False)
        self.gate = nn.Linear(d, c.hidden*2, bias=False)
        self.down = nn.Linear(c.hidden, d, bias=False)

    def forward(self, x, cos, sin):
        b, t, d = x.shape
        q, k, v = self.qkv(self.attn_norm(x)).view(b, t, 3, self.heads, -1).permute(2, 0, 3, 1, 4)

        def rotate(z):
            a, b = z.chunk(2, dim=-1)
            return torch.cat((a*cos-b*sin, b*cos+a*sin), -1).to(z.dtype)

        y = F.scaled_dot_product_attention(rotate(q), rotate(k), v, is_causal=True, scale=self.attention_scale)
        x = x + self.proj(y.transpose(1, 2).reshape_as(x))
        gate, up = self.gate(self.ff_norm(x)).chunk(2, -1)
        return x + self.down(F.silu(gate) * up)


class Decoder(nn.Module):
    def __init__(self, c):
        super().__init__()
        if parameter_count(c) > MAX_STUDENT_PARAMETERS:
            raise ValueError('Track D student exceeds the 50M ceiling')
        head = c.width // c.heads
        if c.width % c.heads or head % 2:
            raise ValueError('need even head dimension')
        freq = 10000 ** (-torch.arange(0, head, 2).float()/head)
        theta = torch.outer(torch.arange(c.context), freq)
        self.register_buffer('cos', theta.cos(), persistent=False)
        self.register_buffer('sin', theta.sin(), persistent=False)
        self.logit_scale = 1.0
        self.embed = nn.Embedding(c.vocab, c.width)
        self.layers = nn.ModuleList(Block(c) for _ in range(c.depth))
        self.norm = nn.RMSNorm(c.width, eps=1e-5)
        nn.init.normal_(self.embed.weight, std=.02)
        for layer in self.layers:
            for mod in (layer.qkv, layer.gate, layer.proj, layer.down):
                scale = math.sqrt(2*c.depth) if mod in (layer.proj, layer.down) else 1
                nn.init.normal_(mod.weight, std=.02/scale)

    def readout(self, x):
        logits = F.linear(self.norm(x), self.embed.weight)
        return logits if self.logit_scale == 1.0 else logits*self.logit_scale

    def forward(self, ids, last=False):
        t = ids.size(1)
        if t > len(self.cos):
            raise ValueError('context exceeded')
        x = self.embed(ids)
        for layer in self.layers:
            x = layer(x, self.cos[:t], self.sin[:t])
        return self.readout(x[:, -1] if last else x)
