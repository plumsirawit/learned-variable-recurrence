"""Pilot V (spec ribeiro_pilotV_value_spec.md §3-§5): labels from full traces, a frozen-trunk value head, and the
search-time scorer.

labels(trace): y(s) = 1 iff the transition graph has a path from s to a closing transition ('C'), else 0.
Hidden state: the parent's final hidden states (after the final LN, before the head) over the policy's own prompt
(goal text [-GOAL:] + SEP, exactly as EvalPolicy/CachedPolicy encode it), mean-pooled over all prompt positions;
computed with decoder K's block program (pe_kvpolicy.program/_rope), fp32, no cache reuse.
Head: pe_c2.value_head.ValueHead semantics (LayerNorm + Linear on the pooled vector), re-implemented here so the
pilot does not depend on the prover-euler C2 package; BCE; AdamW lr 3e-3; batch 256; <= 30 epochs, early stop after 3
epochs without a better calibration log-loss; the best epoch is kept (spec V Amendment 1). Goal text of a state = JOIN.join(goals); JOIN must equal the join TheoremSearch uses before
pol.sample (checked at run time by rp_search's sample probe; bound at Amendment 1)."""
import json, math, random
import torch
import torch.nn as nn
import torch.nn.functional as F

JOIN = "\n"     # the bundle joins a state's goals with "\n" before pol.sample (search.py: "\n".join(goals))


def labels(trace):
    """trace = {"states": [goal lists], "edges": [(a, tactic, status, b)]} -> list of 0/1 per state id."""
    n = len(trace["states"])
    succ = {i: set() for i in range(n)}
    good = set()
    for a, _, st, b in trace["edges"]:
        if st == "C":
            good.add(a)
        elif st == "O" and b >= 0:
            succ[a].add(b)
    changed = True
    while changed:                                     # backward closure: s is good if any successor is good
        changed = False
        for a in range(n):
            if a not in good and succ[a] & good:
                good.add(a); changed = True
    return [int(i in good) for i in range(n)]


class ValueHead(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.ln = nn.LayerNorm(d); self.fc = nn.Linear(d, 1)

    def forward(self, pooled):
        return self.fc(self.ln(pooled)).squeeze(-1)


@torch.no_grad()
def pooled_hidden(pol, text):
    """Mean of the final-LN hidden states over the policy prompt (fp32), for a bundle policy `pol` (CachedPolicy)."""
    return _forward(pol, text)[0].mean(0).float()


@torch.no_grad()
def _forward(pol, text):
    from eval_policy import GOAL, SEP
    from pe_kvpolicy import _rope
    import torch.nn.functional as F2
    m = pol.m
    g = text[-GOAL:] if len(text) > GOAL else text
    ids = torch.tensor([pol._ids(g) + [SEP]], device=pol.dev)
    x = m.emb(ids); P = ids.shape[1]
    mask = None
    if pol.arm.startswith("G"):
        from track_d2.programme_c.model import structure
        allowed = torch.ones(P, P, dtype=torch.bool, device=pol.dev).tril()[None] & structure(ids, pol.vocab)
        mask = (allowed | torch.eye(P, dtype=torch.bool, device=pol.dev)[None])[:, None]
    for kind, i in pol.prog:
        if kind == "ln":
            x = m.loop_ln(x); continue
        b = m.blocks[i]; B, T, D = x.shape
        q, k, v = b.qkv(b.ln1(x)).view(B, T, 3, b.h, D // b.h).permute(2, 0, 3, 1, 4)
        q, k = _rope(m, q, 0), _rope(m, k, 0)
        y = (F2.scaled_dot_product_attention(q, k, v, is_causal=True) if mask is None
             else F2.scaled_dot_product_attention(q, k, v, attn_mask=mask))
        x = x + b.o(y.transpose(1, 2).reshape(B, T, D))
        x = x + b.f2(F2.gelu(b.f1(b.ln2(x))))
    h = m.ln(x)[0]
    return h, m.head(h[-1:]).float()[0]


def hidden_check(pol, text):
    """Identity check (spec V §7): logits from this forward's last position vs decoder K's prefill; max |diff|."""
    from eval_policy import GOAL, SEP
    g = text[-GOAL:] if len(text) > GOAL else text
    lg, _ = pol.prefill(pol._ids(g) + [SEP], 1)
    return float((lg[0] - _forward(pol, text)[1]).abs().max())


def auc(p, y):
    pos = [a for a, b in zip(p, y) if b]; neg = [a for a, b in zip(p, y) if not b]
    if not pos or not neg:
        return float("nan")
    allv = sorted([(a, 1) for a in pos] + [(a, 0) for a in neg])
    r, rank_sum, i = 0, 0.0, 0
    while i < len(allv):                                # average ranks for ties
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        avg = (i + j + 1) / 2
        rank_sum += avg * sum(1 for t in allv[i:j] if t[1])
        i = j
    return (rank_sum - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def train_head(Xtr, ytr, Xcal, ycal, seed=0, epochs=30, lr=3e-3, bs=256, patience=3):
    torch.manual_seed(seed); rng = random.Random(seed)
    h = ValueHead(Xtr.shape[1]); opt = torch.optim.AdamW(h.parameters(), lr=lr)
    best, best_sd, hist = float("inf"), None, []
    idx = list(range(len(ytr)))
    for ep in range(epochs):
        rng.shuffle(idx); h.train()
        for i in range(0, len(idx), bs):
            j = idx[i:i + bs]
            loss = F.binary_cross_entropy_with_logits(h(Xtr[j]), ytr[j].float())
            opt.zero_grad(); loss.backward(); opt.step()
        h.eval()
        with torch.no_grad():
            lc = float(F.binary_cross_entropy_with_logits(h(Xcal), ycal.float()))
        hist.append(round(lc, 5))
        if lc < best:
            best, best_sd, bad = lc, {k: v.clone() for k, v in h.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= patience:
                break
    h.load_state_dict(best_sd); h.eval()
    with torch.no_grad():
        p = torch.sigmoid(h(Xcal)).tolist()
    yc = ycal.tolist()
    brier = sum((a - b) ** 2 for a, b in zip(p, yc)) / len(yc)
    ece = 0.0
    for bi in range(10):
        sel = [(a, b) for a, b in zip(p, yc) if bi / 10 <= a < (bi + 1) / 10 or (bi == 9 and a == 1.0)]
        if sel:
            ece += len(sel) / len(yc) * abs(sum(a for a, _ in sel) / len(sel) - sum(b for _, b in sel) / len(sel))
    return h, {"cal_logloss": round(best, 5), "epochs_logloss": hist, "brier": round(brier, 5),
               "ece10": round(ece, 5), "auc": round(auc(p, yc), 4), "n_train": len(ytr), "n_cal": len(yc),
               "base_rate_train": round(float(ytr.float().mean()), 5), "base_rate_cal": round(sum(yc) / len(yc), 5)}


class Scorer:
    """Search-time value: log max(p(s), 1e-4) for a state's goal list, memoised by state text."""
    def __init__(self, pol, head):
        self.pol, self.head, self.memo = pol, head.to(pol.dev).eval(), {}

    def logv(self, goals):
        return self.logv_text(JOIN.join(goals))

    def logv_text(self, t):
        if t not in self.memo:
            with torch.no_grad():
                p = float(torch.sigmoid(self.head(pooled_hidden(self.pol, t)[None])))
            self.memo[t] = math.log(max(p, 1e-4))
        return self.memo[t]
