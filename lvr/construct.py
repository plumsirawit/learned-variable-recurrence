"""H-cap: hand-constructed ("weight-space programmed") looped transformers.

No training, no teacher.  Weights are written explicitly; the forward pass uses only standard
transformer operations: embeddings, softmax attention (scaled dot products, PAD keys masked),
ReLU MLPs, residual adds, a linear readout, and the Gate-I style upfront depth head
(masked-mean features -> logits -> argmax k).  The recurrent block R is literally the same
function at every iteration (no step input).

Deviations from the trained models (a "programmable variant", reported as such):
  * no LayerNorm (exact constructions with LN are possible but obscure)
  * one-hot position embeddings in a dedicated subspace instead of sinusoidal ones
  * very large attention scale (near-hard attention)
Parameter accounting: `n_params` counts every entry of the weight matrices actually used
(dense count) and `n_nonzero` the structurally required nonzeros.
"""
from __future__ import annotations

import numpy as np

from . import data as D

SCALE = 60.0     # attention sharpness; exp(-60) ~ 1e-26 leakage


class Layout:
    """Residual-stream subspaces."""

    def __init__(self, names_dims):
        self.sl, off = {}, 0
        for n, k in names_dims:
            self.sl[n] = slice(off, off + k)
            off += k
        self.d = off

    def __getitem__(self, n):
        return self.sl[n]


def softmax(x, axis=-1):
    x = x - x.max(axis, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis, keepdims=True)


class Attn:
    """Single head: scores = (z Wq)(z Wk)^T * SCALE, PAD keys masked; out = softmax @ (z Wv) Wo."""

    def __init__(self, d, dk):
        self.Wq, self.Wk = np.zeros((d, dk)), np.zeros((d, dk))
        self.Wv, self.Wo = np.zeros((d, dk)), np.zeros((dk, d))

    def __call__(self, z, keep):
        s = np.einsum("bid,bjd->bij", z @ self.Wq, z @ self.Wk) * SCALE
        s = np.where(keep[:, None, :], s, -1e30)
        return softmax(s) @ (z @ self.Wv) @ self.Wo

    def mats(self):
        return [self.Wq, self.Wk, self.Wv, self.Wo]


class MLP:
    def __init__(self, d, hdim):
        self.W1, self.b1 = np.zeros((d, hdim)), np.zeros(hdim)
        self.W2 = np.zeros((hdim, d))

    def __call__(self, z):
        return np.maximum(z @ self.W1 + self.b1, 0) @ self.W2

    def mats(self):
        return [self.W1, self.b1, self.W2]


def count(mats):
    return sum(m.size for m in mats), sum(int((m != 0).sum()) for m in mats)


# ------------------------------------------------------------------ T1 / T4 pointer chasing
class PointerChaser:
    """Gate-I construction for T1 (and T4 with absorbing terminals).

    z subspaces: TOK (48, token one-hot) | POS (80, position one-hot) | CUR (32, current vertex)
                 | NEW (32, looked-up successor) | HOP (32, hop-count one-hot) | TRM (1, terminal flag)
    E: head A copies the start vertex (pos 66) into CUR at every position; head B copies the hop
       count (pos 68, T1 only) into HOP.
    R (one hop): the attention query maps CUR=s to POS target 2+2s (the successor slot of row s in
       the canonical table) and copies that token into NEW (or raises TRM if it is TERM).
       The MLP then replaces CUR by NEW (unless TRM: absorbing state, CUR unchanged) and clears NEW/TRM.
    H: masked mean of HOP = one-hot(h) -> logits; argmax k = h  (T4: constant k = K_max).
    D: readout logits = SCALE * CUR at the first query slot.
    """

    def __init__(self, terminal: bool = False, n_vert: int = D.N_VERT, k_max: int = 16):
        self.terminal, self.n, self.k_max = terminal, n_vert, k_max
        L = self.L = Layout([("TOK", D.VOCAB_SIZE), ("POS", D.SEQ_LEN), ("CUR", 32), ("NEW", 32),
                             ("HOP", 32), ("TRM", 1)])
        d = L.d
        P0, T0 = L["POS"].start, L["TOK"].start
        start_pos = 1 + 2 * n_vert + 1             # token after START
        hop_pos = start_pos + 2                    # token after HOPS (T1)
        # ---- E: two copy heads (constant query against a fixed position) ----
        self.bias_dim = d                           # we add a constant-1 feature via TOK of any token
        self.EA, self.EB = Attn(d, 1), Attn(d, 1)
        for head, pos, dst in ((self.EA, start_pos, "CUR"), (self.EB, hop_pos, "HOP")):
            head.Wq[T0:T0 + D.VOCAB_SIZE, 0] = 1.0  # every real token has a 1 in TOK -> constant query
            head.Wk[P0 + pos, 0] = 1.0
            head.Wv = np.zeros((d, 32)); head.Wo = np.zeros((32, d))
            for v in range(32):
                head.Wv[T0 + D.NUM0 + v, v] = 1.0
                head.Wo[v, L[dst].start + v] = 1.0
        # ---- R: lookup head + update MLP ----
        self.RA = Attn(d, D.SEQ_LEN)
        self.RA.Wq = np.zeros((d, D.SEQ_LEN)); self.RA.Wk = np.zeros((d, D.SEQ_LEN))
        for s in range(n_vert):
            self.RA.Wq[L["CUR"].start + s, 2 + 2 * s] = 1.0      # CUR=s -> query position 2+2s
        for j in range(D.SEQ_LEN):
            self.RA.Wk[P0 + j, j] = 1.0
        self.RA.Wv = np.zeros((d, 33)); self.RA.Wo = np.zeros((33, d))
        for v in range(32):
            self.RA.Wv[T0 + D.NUM0 + v, v] = 1.0
            self.RA.Wo[v, L["NEW"].start + v] = 1.0
        self.RA.Wv[T0 + D.TERM, 32] = 1.0
        self.RA.Wo[32, L["TRM"].start] = 1.0
        # MLP: for each vertex value c: CUR_c += relu(NEW_c - TRM) - relu(CUR_c - TRM)... implemented as
        #   gate g = 1 - TRM (TRM in {0,1}); CUR <- g*NEW + (1-g)*CUR ; NEW <- 0 ; TRM <- 0
        # using units  u1_c = relu(NEW_c - TRM), u2_c = relu(CUR_c - TRM)  (values are 0/1):
        #   CUR += u1 - u2 ; NEW -= relu(NEW) ; TRM -= relu(TRM)
        H = 32 * 3 + 1
        self.RM = MLP(d, H)
        for c in range(32):
            self.RM.W1[L["NEW"].start + c, c] = 1.0; self.RM.W1[L["TRM"].start, c] = -1.0
            self.RM.W1[L["CUR"].start + c, 32 + c] = 1.0; self.RM.W1[L["TRM"].start, 32 + c] = -1.0
            self.RM.W1[L["NEW"].start + c, 64 + c] = 1.0
            self.RM.W2[c, L["CUR"].start + c] = 1.0
            self.RM.W2[32 + c, L["CUR"].start + c] = -1.0
            self.RM.W2[64 + c, L["NEW"].start + c] = -1.0
        self.RM.W1[L["TRM"].start, 96] = 1.0
        self.RM.W2[96, L["TRM"].start] = -1.0
        # ---- H: upfront depth head on z0 ----
        self.Hw = np.zeros((d, k_max))
        if not terminal:
            for k in range(1, k_max + 1):
                self.Hw[L["HOP"].start + k, k - 1] = 1.0
        else:
            self.Hw[T0:T0 + D.VOCAB_SIZE, k_max - 1] = 1.0          # constant: always K_max
        # ---- D: readout ----
        self.Wout = np.zeros((d, D.NUM_CLASSES))
        for c in range(32):
            self.Wout[L["CUR"].start + c, c] = SCALE

    def embed(self, x):
        B, Lq = x.shape
        z = np.zeros((B, Lq, self.L.d))
        np.put_along_axis(z[..., self.L["TOK"]], x[..., None], 1.0, axis=-1)
        z[..., self.L["POS"]] = np.eye(Lq)[None]
        return z

    def heads(self, z0, keep):
        w = keep[..., None].astype(float)
        feat = (z0 * w).sum(1) / w.sum(1)
        return feat @ self.Hw                                          # [B, K]

    def forward(self, x, k=None):
        keep = x != D.PAD
        z = self.embed(x)
        z = z + self.EA(z, keep) + self.EB(z, keep)
        kk = self.heads(z, keep).argmax(-1) + 1 if k is None else np.full(len(x), k)
        for t in range(int(kk.max())):
            act = (kk > t)[:, None, None]
            zn = z + self.RA(z, keep)
            zn = zn + self.RM(zn)
            z = np.where(act, zn, z)
        return z[:, D.QUERY_START] @ self.Wout, kk

    def param_count(self):
        mats = (self.EA.mats() + self.EB.mats() + self.RA.mats() + self.RM.mats() + [self.Hw, self.Wout])
        return count(mats)


def evaluate(model, split: dict, task: int, k=None, bs=256):
    a = split[task]
    x = a["tokens"].astype(np.int64)
    y = a["labels"][:, 0].astype(np.int64)
    preds, ks = [], []
    for i in range(0, len(x), bs):
        lg, kk = model.forward(x[i:i + bs], k)
        preds.append(lg.argmax(-1)); ks.append(kk)
    p, kk = np.concatenate(preds), np.concatenate(ks)
    diff = a["difficulty"]
    acc = (p == y)
    return {"em": float(acc.mean()), "by_d": {int(d): float(acc[diff == d].mean()) for d in np.unique(diff)},
            "mean_k": float(kk.mean())}
