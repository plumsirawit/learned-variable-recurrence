"""Calibrated System-1 value head (C2 arm 4): predict P(goal proved within budget B) from the policy's final
hidden states (Policy.forward(ids, hidden=True) -> (logits, x)), trained with a proper scoring rule.
Calibration metrics: Brier score, ECE (equal-width bins), reliability table. Priority hook: best-first key
cum_logprob + beta * log p (beta fixed in the preregistration)."""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class ValueHead(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.ln = nn.LayerNorm(d)
        self.fc = nn.Linear(d, 1)

    def forward(self, hidden, goal_len):
        """hidden [B, T, d]; goal_len [B] = number of goal tokens (+SEP) to pool over."""
        B, T, _ = hidden.shape
        pos = torch.arange(T, device=hidden.device)[None]
        m = (pos < goal_len[:, None]).float()[..., None]
        pooled = (hidden * m).sum(1) / m.sum(1).clamp_min(1)
        return self.fc(self.ln(pooled)).squeeze(-1)          # logits


def loss(logits, y, kind="log"):
    y = y.float()
    if kind == "log":
        return F.binary_cross_entropy_with_logits(logits, y)
    return ((torch.sigmoid(logits) - y) ** 2).mean()          # Brier


def brier(p, y):
    return float(sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / max(1, len(p)))


def reliability(p, y, bins=10):
    rows = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, pi in enumerate(p) if (lo <= pi < hi) or (b == bins - 1 and pi == 1.0)]
        if idx:
            rows.append({"bin": b, "n": len(idx), "mean_p": sum(p[i] for i in idx) / len(idx),
                         "frac_pos": sum(y[i] for i in idx) / len(idx)})
    return rows


def ece(p, y, bins=10):
    n = max(1, len(p))
    return float(sum(r["n"] / n * abs(r["mean_p"] - r["frac_pos"]) for r in reliability(p, y, bins)))


def priority(cum_logprob, p, beta):
    return cum_logprob + beta * math.log(max(p, 1e-9))
