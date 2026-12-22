"""Thin adapter to this checkout's Science decoder. No runner or dataset loading."""
import math
import random
import torch
from scripts import train_tacgen as tg

from ..cpu_budget import require

SCIENCE = "bb9cb9c6a74aa01e1b71cd50f60f59fe361811ac2980d58fa319cff6e5b1f35d"
GOAL = 1200
SHAPES = {
    "D8-42M": (640, 10, 2816, 8),
    "R-LN-42M": (896, 14, 4032, 4),
    "R-LN-21M": (640, 10, 2816, 4),
    "D4-42M": (896, 14, 4032, 4),
    "G4-42M": (896, 14, 4032, 4),
    "D8-84M": (896, 14, 4032, 8),
}


def count(arm, nv):
    d, h, f, n = SHAPES[arm]
    require(d == h * 64)
    return nv*d + n*(4*d*d + 2*d*f + 9*d + f) + 2*d*(1 + arm.startswith("R-"))


def depth(rng):
    p, k = 1., 1
    while True:
        p *= rng.random()
        if p <= math.exp(-2):
            return min(6, k)
        k += 1


def order(n, seed, epoch):
    require(0 <= epoch < 4)
    indices = list(range(n))
    rng = random.Random(seed)
    for _ in range(epoch + 1):
        rng.shuffle(indices)
    return indices


def encode(g, t, vocab):
    require(t.strip() and len(t) <= 192 and g.strip())
    x = [vocab.get(c, tg.UNK) for c in g[-GOAL:]]
    return x + [tg.SEP] + [vocab.get(c, tg.UNK) for c in t.strip()] + [tg.EOS], len(x)+1


def structure(ids, vocab):
    """Science struct_mask with rectangular scatter in place of variable-size index lists."""
    b, n = ids.shape
    pos = torch.arange(n, device=ids.device)
    goal = (ids == tg.SEP).long().cumsum(1) == 0

    def marked(chars):
        keys = ids.new_tensor([vocab[c] for c in chars if c in vocab])
        return torch.isin(ids, keys) & goal

    opening, closing = marked("([{⟨⦃"), marked(")]}⟩⦄")
    level = (opening.long() - closing.long()).cumsum(1).clamp_min(0)
    row = level + closing.long()
    group = torch.full_like(ids, -1)
    edges = torch.zeros(b, n, n, dtype=torch.bool, device=ids.device)
    for d in range(1, min(24, int(row.max())) + 1):
        last = torch.where(opening & (level == d), pos, -1).cummax(1).values
        group = torch.where(row == d, last, group)
        # Missing edges fall on the diagonal, already allowed by band 16.
        key = torch.where((row >= d) & (last >= 0), last, pos)
        edges.scatter_(2, key.unsqueeze(-1), True)
    edges |= (group[:, :, None] == group[:, None]) & (row[:, :, None] == row[:, None])
    edges |= (pos[:, None] - pos).abs() <= 16
    edges[:, :, 0] = True
    edges[:, :, 1:] |= (ids[:, :-1] == vocab.get("\n", -1))[:, None]
    return edges | ~goal[:, :, None]


class Policy(tg.TacGen):
    def __init__(self, arm, vocab):
        d, h, f, layers = SHAPES[arm]
        nv = len(vocab) + 4
        require(sorted(vocab.values()) == list(range(4, nv)))
        super().__init__(nv, d=d, h=h, ffn=f, L=layers, maxlen=GOAL + 194)
        self.arm, self.vocab = arm, vocab
        self.r_now = 3
        if arm.startswith("R-"):
            # Science registers the shared LN before final LN and head. Preserve
            # parameter iteration and optimizer state ordering as well as names.
            ln, head = self.ln, self.head
            del self.ln, self.head
            self.loop_ln = torch.nn.LayerNorm(d)
            self.ln, self.head = ln, head
        require(sum(p.numel() for p in self.parameters()) == count(arm, nv))

    def forward(self, ids, keep=None, hidden=False):
        if self.arm.startswith("D"):
            return super().forward(ids, keep, hidden)
        x = self.emb(ids)
        mask = None
        n = ids.shape[1]
        graph = self.arm.startswith("G")
        if graph or keep is not None:
            allowed = torch.ones(n, n, dtype=torch.bool, device=ids.device).tril()[None]
            if keep is not None:
                allowed = allowed & keep[:, None, :]
            if graph:
                allowed = allowed & structure(ids, self.vocab)
            mask = (allowed | torch.eye(n, dtype=torch.bool, device=ids.device)[None])[:, None]
        if graph:
            for block in self.blocks:
                x = block(x, self.rope, mask=mask)
        else:
            r = self.r_now if self.training else 3
            require(1 <= r <= 6)
            x = self.blocks[0](x, self.rope, mask=mask)
            for _ in range(r):
                for i in (1, 2):
                    x = self.blocks[i](x, self.rope, mask=mask)
                x = self.loop_ln(x)
            x = self.blocks[3](x, self.rope, mask=mask)
        x = self.ln(x)
        return (self.head(x), x) if hidden else self.head(x)
