"""GRPO-style group-relative policy update (C1 prereg §6 outline; C2 draft).

Reward 1 iff a verified proof of the original target, else 0 (no partial credit). For a group of G sampled
tactic sequences at one state: advantage A_i = (r_i - mean(r)) / (std(r) + eps); all-equal groups give 0.
Token-level clipped surrogate with a KL penalty to the reference (the C1 student), k3 estimator
KL ~ exp(ref - new) - (ref - new) - 1, averaged per sequence then over the group.
"""
import torch
import torch.nn.functional as F


def group_advantages(rewards, eps=1e-6):
    r = torch.as_tensor(rewards, dtype=torch.float32)
    sd = r.std(unbiased=False)
    if float(sd) < eps:
        return torch.zeros_like(r)
    return (r - r.mean()) / (sd + eps)


def token_logprobs(model, ids, tgt):
    """ids, tgt: [B, T] (tgt = -100 where unlabeled). Returns per-token logprobs [B, T] (0 where unlabeled)
    and the label mask."""
    logits = model(ids).float()
    lp = torch.log_softmax(logits, -1)
    mask = tgt != -100
    g = lp.gather(-1, tgt.clamp_min(0).unsqueeze(-1)).squeeze(-1)
    return torch.where(mask, g, torch.zeros_like(g)), mask


def grpo_loss(lp_new, lp_old, lp_ref, adv, mask, clip=0.2, kl_coef=0.05):
    """lp_*: [B, T] per-token logprobs (new requires grad; old/ref detached); adv: [B]; mask: [B, T] bool.
    Returns (loss, stats)."""
    m = mask.float()
    ratio = torch.exp(lp_new - lp_old)
    a = adv[:, None]
    surr = torch.minimum(ratio * a, ratio.clamp(1 - clip, 1 + clip) * a)
    d = lp_ref - lp_new
    kl = torch.exp(d) - d - 1
    per_tok = -(surr - kl_coef * kl)
    per_seq = (per_tok * m).sum(1) / m.sum(1).clamp_min(1)
    loss = per_seq.mean()
    with torch.no_grad():
        stats = {"kl": float(((kl * m).sum() / m.sum().clamp_min(1))),
                 "clipfrac": float((((ratio - 1).abs() > clip).float() * m).sum() / m.sum().clamp_min(1))}
    return loss, stats


def batch_windows(pairs_windows, device="cpu"):
    """pairs_windows: list of single-window (ids, p) -> padded ids/tgt tensors (fit.py target layout)."""
    T = max(len(s) for s, _ in pairs_windows)
    ids = torch.zeros((len(pairs_windows), T), dtype=torch.long)
    tgt = torch.full((len(pairs_windows), T), -100, dtype=torch.long)
    for i, (s, p) in enumerate(pairs_windows):
        st = torch.as_tensor(s, dtype=torch.long)
        ids[i, :len(s)] = st
        tgt[i, p - 1:len(s) - 1] = st[p:]
    return ids.to(device), tgt.to(device)
