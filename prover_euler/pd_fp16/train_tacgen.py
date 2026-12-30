#!/usr/bin/env python3
"""M4 v0 policy: character-level decoder-only transformer that generates a tactic from a pretty-printed goal.

Sequence: [goal chars (last GOAL_MAX)] SEP [tactic chars] EOS. Loss on the tactic part only.
Data: /tmp/lvr-spongn/mathlib_ds/{train,dev}.jsonl.gz (scripts/mathlib_dataset.py). Track (spec "track"):
"atomic" trains only on atomic-class targets; "auto" on all targets.
Spec JSON: name, seed, track, steps, bs, d, L, h, ffn, lr, warmup, device, vram_frac, eval_every.
Outputs /tmp/lvr-spongn/runs_m4/<name>/{weights.pt, vocab.json, log.jsonl, result.json}."""
import gzip
import json
import math
import os
import random
import sys
import time
from pathlib import Path

SPEC = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("{") else {}
if SPEC.get("device", "cuda") == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

DS = Path("/tmp/lvr-spongn/mathlib_ds")
ROOT = Path("/tmp/lvr-spongn/runs_m4")
GOAL_MAX, TAC_MAX = 768, 192
PAD, SEP, EOS, UNK = 0, 1, 2, 3
AMP_DTYPE = torch.float16 if SPEC.get("amp") == "fp16" else torch.bfloat16   # Euler addendum 1 (Turing): fp16 autocast
TOK = None          # R-tok: optional tokenizer (lvr/rtok.py; spec "tok" = its directory). None = characters (v1).


PREM_SEP = "\n⊣ "                                     # goal + PREM_SEP + space-separated retrieved premise names


def with_premises(goal, names):
    return goal + PREM_SEP + " ".join(names) if names else goal


def strict_atomic(tac):
    """No automation tactic name anywhere in the tactic text (catches `exact fun _ => by grind`)."""
    import re
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import mathlib_dataset as MD
    return not (set(re.findall(r"[A-Za-z_][\w?!']*", tac)) & MD.AUTO)


def load(split, track, premises=None, k=16, strict=False):
    """premises: path pattern of retrieval files ({split} placeholder), one JSON list of names per record line."""
    out = []
    pf = gzip.open(str(premises).format(split=split), "rt") if premises else None
    with gzip.open(DS / f"{split}.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            names = json.loads(next(pf))[:k] if pf else None
            if track == "atomic" and r["cls"] != "atomic":
                continue
            if not r["tactic"].strip() or len(r["tactic"]) > TAC_MAX or not r["goal"].strip():
                continue
            if track == "atomic" and strict and not strict_atomic(r["tactic"]):
                continue
            out.append((with_premises(r["goal"], names), r["tactic"].strip()))
    return out


def build_vocab(pairs, min_count=20):
    from collections import Counter
    c = Counter()
    for g, t in pairs:
        c.update(g); c.update(t)
    chars = sorted(ch for ch, n in c.items() if n >= min_count)
    return {ch: i + 4 for i, ch in enumerate(chars)}


def encode(goal, tac, vocab):
    if TOK is not None:                                    # GOAL_MAX / TAC_MAX count tokens here
        g = TOK.encode(goal)[-GOAL_MAX:] if goal else []
        t = TOK.encode(tac)[:TAC_MAX] + [EOS]
        return g + [SEP] + t, len(g) + 1
    g = [vocab.get(ch, UNK) for ch in goal[-GOAL_MAX:]]
    t = [vocab.get(ch, UNK) for ch in tac] + [EOS]
    return g + [SEP] + t, len(g) + 1


def _char_id_spans(text):
    """(start, end, identifier) character ranges of leanlex ID lexemes (character pointer arm, R-tok stage 2)."""
    if str(Path(__file__).resolve().parents[1]) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from lvr import leanlex
    out, pos = [], 0
    for k, t in leanlex.lex(text):
        if k == "ID":
            out.append((pos, pos + len(t), t))
        pos += len(t)
    return out


def encode_ptr(goal, tac, vocab=None):
    """R-tok pointer arm (lexical tokenizer, or characters when TOK is None: then token = character and identifier
    spans come from leanlex over the raw strings): like encode, plus
    ctx = [(key position = last token, identifier, first token)] of identifiers in the (truncated) goal+premise context and
    spans = [(a, b, identifier)] seq index ranges of identifier lexemes in the tactic."""
    if TOK is None:                                        # characters (stage 2, arm CP)
        off = max(0, len(goal) - GOAL_MAX)
        g = [vocab.get(ch, UNK) for ch in goal[off:]]
        t = [vocab.get(ch, UNK) for ch in tac[:TAC_MAX]]
        p = len(g) + 1
        ctx = [(b - off - 1, i, a - off) for a, b, i in _char_id_spans(goal) if a >= off]
        spans = [(p + a, p + b, i) for a, b, i in _char_id_spans(tac) if b <= len(t)]
        return g + [SEP] + t + [EOS], p, ctx, spans
    gs, ts = [], []
    g = TOK.encode(goal, gs) if goal else []
    off = max(0, len(g) - GOAL_MAX); g = g[off:]
    t = TOK.encode(tac, ts)[:TAC_MAX]
    p = len(g) + 1
    ctx = [(b - off - 1, i, a - off) for a, b, i in gs if a >= off]       # key = last token of the identifier
    spans = [(p + a, p + b, i) for a, b, i in ts if b <= len(t)]
    return g + [SEP] + t + [EOS], p, ctx, spans


def ptr_nll(m, exs, dev):
    """Sum of tactic log-likelihoods under the copy mixture and the number of target tokens.
    At every tactic position a gate g chooses copy vs generate; generating keeps the token distribution (x (1-g)).
    For an identifier lexeme spanning seq [a, b) the likelihood is
      g[a-1] * sum_{context starts j with the same identifier} alpha[a-1, j]  +  prod_{t=a-1}^{b-2} (1-g[t]) p(tok[t+1]);
    a copy emits the identifier's tokens, so positions inside a copied span cost nothing. Only the canonical paths
    (whole identifiers) are summed, so the NLL is an upper bound on the model's true string NLL (conservative)."""
    ids, tgt = batchify([(s, p) for s, p, _, _ in exs], dev)
    logits, h = m(ids, hidden=True)
    lp_tok = -F.cross_entropy(logits.float().transpose(1, 2), tgt, ignore_index=-100, reduction="none")
    z = m.pg(h).float()[..., 0]
    on = tgt != -100
    gen = torch.where(on, lp_tok + F.logsigmoid(-z), torch.zeros_like(lp_tok))
    total = gen.sum()
    bi, ti, si, ei, rows = [], [], [], [], []
    B, T = ids.shape
    cmask = torch.zeros(B, T, dtype=torch.bool)
    for b, (s, p, ctx, spans) in enumerate(exs):
        for j, _, _ in ctx:
            cmask[b, j] = True
        for a, e, ident in spans:
            match = torch.zeros(T, dtype=torch.bool)
            for j, i2, _ in ctx:
                if i2 == ident:
                    match[j] = True
            bi.append(b); ti.append(a - 1); si.append(a - 1); ei.append(e - 1); rows.append(match)
    if bi:
        bi_t = torch.tensor(bi, device=dev); ti_t = torch.tensor(ti, device=dev)
        q = m.pq(h[bi_t, ti_t]).float()                                     # (S, d)
        kb = m.pk(h).float()                                                # (B, T, d); not gathered per span:
        sc = torch.zeros(len(bi), T, device=dev)                            # S x T x d is too large for chars
        for b in range(B):
            sel = (bi_t == b).nonzero()[:, 0]
            if len(sel):
                sc = sc.index_copy(0, sel, (q[sel] @ kb[b].T).float())
        sc = sc / math.sqrt(q.shape[-1])
        cm = cmask.to(dev)[bi_t]
        la = torch.log_softmax(sc.masked_fill(~cm, -1e9), -1)
        M = torch.stack(rows).to(dev) & cm
        copy = F.logsigmoid(z[bi_t, ti_t]) + torch.logsumexp(la.masked_fill(~M, -float("inf")), -1)
        cs = torch.cat([torch.zeros(B, 1, device=dev), gen.cumsum(1)], 1)
        span_gen = cs[bi_t, torch.tensor(ei, device=dev)] - cs[bi_t, torch.tensor(si, device=dev)]
        total = total + (torch.logaddexp(copy, span_gen) - span_gen).sum()
    return total, int(on.sum())


class Block(nn.Module):
    def __init__(self, d, h, ffn):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.o = nn.Linear(d, 3 * d), nn.Linear(d, d)
        self.f1, self.f2 = nn.Linear(d, ffn), nn.Linear(ffn, d)
        self.h = h

    def forward(self, x, rope, mask=None, kv=None):
        B, T, D = x.shape
        q, k, v = self.qkv(self.ln1(x)).view(B, T, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
        q, k = rope(q), rope(k)
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=mask, is_causal=mask is None)
        x = x + self.o(y.transpose(1, 2).reshape(B, T, D))
        return x + self.f2(F.gelu(self.f1(self.ln2(x))))


OPEN_BR, CLOSE_BR = "([{⟨⦃", ")]}⟩⦄"


def struct_ids(vocab, band=16):
    """Science v2 family G: token ids the structure mask needs (characters only)."""
    return {"open": [vocab[c] for c in OPEN_BR if c in vocab], "close": [vocab[c] for c in CLOSE_BR if c in vocab],
            "nl": vocab.get("\n", -1), "band": band}


def model_from_spec(sp, nv, vocab=None):
    """One constructor for training and search (Science v2): dense (default), recurrent (spec "loop") and
    structure-masked (spec "gmask") families share every other component."""
    st = struct_ids(vocab, sp["gmask"].get("band", 16)) if sp.get("gmask") else None
    return TacGen(nv, d=sp.get("d", 320), L=sp.get("L", 4), h=sp.get("h", 8), ffn=sp.get("ffn", 1280),
                  ptr=bool(sp.get("ptr")), loop=sp.get("loop"), struct=st)


class TacGen(nn.Module):
    def __init__(self, nv, d=320, L=4, h=8, ffn=1280, maxlen=None, ptr=False, loop=None, struct=None):
        """loop (family R): {"pre": a, "core": b, "coda": c, "r": rbar}. Blocks = a prelude + b shared core blocks
        applied r times + c coda blocks; block applications = a + b*r + c (L is ignored). Training samples r per step
        (set_r); evaluation uses r_eval (default rbar). struct (family G): bracket-tree mask on the goal part."""
        maxlen = maxlen or GOAL_MAX + TAC_MAX + 2
        super().__init__()
        self.emb = nn.Embedding(nv, d)
        if ptr:                                   # R-tok pointer arm: copy query/key and copy gate
            self.pq, self.pk, self.pg = nn.Linear(d, d), nn.Linear(d, d), nn.Linear(d, 1)
        self.loop, self.struct = loop, struct
        if loop:
            L = loop["pre"] + loop["core"] + loop["coda"]
            self.r_now = self.r_eval = loop["r"]
        self.blocks = nn.ModuleList(Block(d, h, ffn) for _ in range(L))
        if loop and loop.get("ln"):               # 21 Dec (interface series): LayerNorm the carried state after each core pass
            self.loop_ln = nn.LayerNorm(d)
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, nv, bias=False)
        self.head.weight = self.emb.weight
        hd = d // h
        inv = 1.0 / (10000 ** (torch.arange(0, hd, 2).float() / hd))
        ang = torch.arange(maxlen).float()[:, None] * inv[None]
        self.register_buffer("cos", ang.cos(), persistent=False)
        self.register_buffer("sin", ang.sin(), persistent=False)
        self.apply(self._init)

    @staticmethod
    def _init(mod):
        if isinstance(mod, (nn.Linear, nn.Embedding)):
            nn.init.normal_(mod.weight, std=0.02)
            if getattr(mod, "bias", None) is not None:
                nn.init.zeros_(mod.bias)

    def block_seq(self):
        if not self.loop:
            return list(self.blocks)
        a, b = self.loop["pre"], self.loop["core"]
        r = self.r_now if self.training else self.r_eval
        bl = list(self.blocks)
        return bl[:a] + bl[a:a + b] * r + bl[a + b:]

    def block_apps(self, eval_depth=False):
        if eval_depth and self.loop:
            return self.loop["pre"] + self.loop["core"] * self.r_eval + self.loop["coda"]
        return len(self.block_seq())

    def set_r(self, rng):
        """Family R training: r ~ 1 + Poisson(rbar - 1), capped at 2*rbar (randomised depth, Geiping et al. 2025)."""
        rbar = self.loop["r"]; lam = rbar - 1; k, p, L = 0, 1.0, math.exp(-lam)
        while True:                               # Knuth Poisson sampler; no numpy dependency
            p *= rng.random()
            if p <= L:
                break
            k += 1
        self.r_now = max(1, min(2 * rbar, 1 + k))

    def struct_mask(self, ids):
        """(B, T, T) bool, True = allowed (before causality). Goal positions (before SEP) attend to: a +-band
        window; their own innermost bracket group; the opening brackets of all enclosing groups (tree edges up);
        line starts (hypothesis hubs) and position 0. Positions from SEP on (the tactic) attend everywhere."""
        st = self.struct; B, T = ids.shape; dv = ids.device
        pos = torch.arange(T, device=dv)
        sep_at = torch.where((ids == SEP).any(1), (ids == SEP).float().argmax(1), torch.full((B,), T, device=dv))
        goal = pos[None] < sep_at[:, None]
        op = torch.isin(ids, torch.tensor(st["open"], device=dv)) & goal
        cl = torch.isin(ids, torch.tensor(st["close"], device=dv)) & goal
        depth = (op.long() - cl.long()).cumsum(1).clamp(min=0)     # depth after this token
        dpos = torch.where(cl, depth + 1, depth)                   # a closer belongs to the group it closes
        Dmax = min(int(dpos.max()) if dpos.numel() else 0, 24)
        grp = torch.full((B, T), -1, dtype=torch.long, device=dv)  # -1 = top level
        allow = torch.zeros(B, T, T, dtype=torch.bool, device=dv)
        bi = torch.arange(B, device=dv)[:, None].expand(B, T)
        for lev in range(1, Dmax + 1):
            o = op & (depth == lev)
            last = torch.where(o, pos[None].expand(B, T), torch.full((B, T), -1, device=dv)).cummax(1).values
            grp = torch.where(dpos == lev, last, grp)
            inside = (dpos >= lev) & (last >= 0)
            allow[bi[inside], pos[None].expand(B, T)[inside], last[inside]] = True   # edge to enclosing opener
        allow |= (grp[:, :, None] == grp[:, None, :]) & (dpos[:, :, None] == dpos[:, None, :])
        allow |= (pos[None, :, None] - pos[None, None, :]).abs() <= st["band"]
        hub = torch.zeros(B, T, dtype=torch.bool, device=dv); hub[:, 0] = True
        hub[:, 1:] = ids[:, :-1] == st["nl"]
        allow |= hub[:, None, :]
        allow |= ~goal[:, :, None]                                # tactic rows unrestricted
        return allow

    def rope(self, x):
        T = x.shape[-2]
        c, s = self.cos[:T], self.sin[:T]
        x1, x2 = x[..., ::2], x[..., 1::2]
        return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)

    def forward(self, ids, keep=None, hidden=False):
        """keep: optional (B, T) bool of real tokens; masks left padding (bug fix 16 Dec: greedy_batch padding was
        attended to). Each position may attend to itself so pad rows stay finite."""
        x = self.emb(ids)
        mask = None
        T = ids.shape[1]
        if keep is not None or self.struct is not None:
            cau = torch.ones(T, T, dtype=torch.bool, device=ids.device).tril()[None]
            if keep is not None:
                cau = cau & keep[:, None, :]
            if self.struct is not None:
                cau = cau & self.struct_mask(ids)
            mask = (cau | torch.eye(T, dtype=torch.bool, device=ids.device)[None])[:, None]
        if self.loop and self.loop.get("ln"):
            a, nb = self.loop["pre"], self.loop["core"]; bl = list(self.blocks)
            r = self.r_now if self.training else self.r_eval
            run = lambda b, x: b(x, self.rope, mask=mask) if mask is not None else b(x, self.rope)
            for b in bl[:a]:
                x = run(b, x)
            for _ in range(r):
                for b in bl[a:a + nb]:
                    x = run(b, x)
                x = self.loop_ln(x)
            for b in bl[a + nb:]:
                x = run(b, x)
        else:
            for b in self.block_seq():
                x = b(x, self.rope, mask=mask) if mask is not None else b(x, self.rope)
        x = self.ln(x)
        return (self.head(x), x) if hidden else self.head(x)


def batchify(exs, dev):
    T = max(len(s) for s, _ in exs)
    ids = torch.full((len(exs), T), PAD, dtype=torch.long)
    tgt = torch.full((len(exs), T), -100, dtype=torch.long)
    for i, (s, p) in enumerate(exs):
        ids[i, :len(s)] = torch.tensor(s)
        tgt[i, p - 1:len(s) - 1] = torch.tensor(s[p:])
    return ids.to(dev), tgt.to(dev)


@torch.no_grad()
def greedy_batch(m, goals, vocab, inv, dev, maxt=TAC_MAX):
    """Batched greedy decoding (left-padded prompts; recompute per step)."""
    pr = [encode(g, "", vocab)[0][:-1] for g in goals]
    P = max(len(x) for x in pr)
    ids = torch.full((len(pr), P), PAD, dtype=torch.long)
    for i, x in enumerate(pr):
        ids[i, P - len(x):] = torch.tensor(x)
    ids = ids.to(dev); done = torch.zeros(len(pr), dtype=torch.bool, device=dev); outs = []
    for _ in range(maxt):
        with torch.autocast(dev.type, dtype=AMP_DTYPE, enabled=dev.type == "cuda"):
            nxt = m(ids, keep=ids != PAD)[:, -1].argmax(-1)
        nxt = torch.where(done, torch.full_like(nxt, EOS), nxt)
        outs.append(nxt); done |= nxt == EOS
        ids = torch.cat([ids, nxt[:, None]], 1)
        if bool(done.all()):
            break
    res = []
    for row in torch.stack(outs, 1).tolist():
        if TOK is not None:
            res.append(TOK.decode(row[:row.index(EOS)] if EOS in row else row)); continue
        t = []
        for i in row:
            if i == EOS:
                break
            t.append(inv.get(i, "?"))
        res.append("".join(t))
    return res


def main():
    sp = SPEC
    random.seed(sp["seed"]); torch.manual_seed(sp["seed"])
    dev = torch.device(sp.get("device", "cuda"))
    if dev.type == "cuda":
        torch.cuda.set_per_process_memory_fraction(sp.get("vram_frac", 0.2), 0)
    out = ROOT / sp["name"]; out.mkdir(parents=True, exist_ok=True)
    global GOAL_MAX
    GOAL_MAX = sp.get("goal_max", GOAL_MAX)
    pk = dict(premises=sp.get("premises"), k=sp.get("prem_k", 16), strict=sp.get("strict", False))
    tr = load("train", sp["track"], **pk); dv = load("dev", sp["track"], **pk)
    extra = []                                   # P2: verified found-proof pairs (scripts/ei_extract.py)
    if sp.get("extra"):
        extra = [(d["goal"], d["tactic"]) for d in map(json.loads, gzip.open(sp["extra"], "rt"))
                 if len(d["tactic"]) <= TAC_MAX]
    vpath = ROOT / "vocab.json"
    if sp.get("tok"):
        global TOK
        import shutil
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from lvr import rtok
        TOK = rtok.load(sp["tok"]); vocab = TOK.vocab
        for fn in ("tok.json", "bpe.json"):
            if (Path(sp["tok"]) / fn).exists():
                shutil.copy(Path(sp["tok"]) / fn, out / fn)
    elif vpath.exists():
        vocab = json.loads(vpath.read_text())
    else:
        vocab = build_vocab(load("train", "auto")); vpath.write_text(json.dumps(vocab))
    (out / "vocab.json").write_text(json.dumps(vocab))
    inv = {i: ch for ch, i in vocab.items()}
    PTR = bool(sp.get("ptr"))
    assert not PTR or TOK is None or TOK.meta.get("type") == "lex", "ptr needs a lexical tokenizer or characters"
    enc = (lambda g, t, v: encode_ptr(g, t, v)) if PTR else encode
    assert not (sp.get("gmask") and (PTR or TOK is not None)), "gmask is defined for plain characters"
    m = model_from_spec(sp, len(vocab) + 4, vocab).to(dev)
    if sp.get("compile"):                        # speed (20 Dec): compile each block in place; state-dict keys unchanged
        for b in m.blocks:
            b.compile(dynamic=True)
    rrng = random.Random(sp["seed"] + 1000)      # family R depth sampler; separate stream keeps data order identical
    if sp.get("init"):                           # P2: fine-tune from an existing run's weights
        m.load_state_dict(torch.load(Path(sp["init"]) / "weights.pt", map_location=dev))
        vocab_init = json.loads((Path(sp["init"]) / "vocab.json").read_text())
        assert vocab_init == vocab, "init run has a different vocabulary"
    n_params = sum(p.numel() for p in m.parameters())
    lr0, steps, bs, wu = sp.get("lr", 3e-4), sp.get("steps", 50000), sp.get("bs", 64), sp.get("warmup", 1000)
    opt = torch.optim.AdamW(m.parameters(), lr=lr0, betas=(0.9, 0.95), weight_decay=0.01)
    scaler = torch.amp.GradScaler("cuda", enabled=AMP_DTYPE == torch.float16 and dev.type == "cuda")   # identity when disabled
    enc_tr = None
    drng = random.Random(7); dsub = drng.sample(dv, min(2000, len(dv)))
    dev_b = [enc(g, t, vocab) for g, t in dsub]
    dev_chars = sum(len(t) + 1 for _, t in dsub)          # tactic chars + EOS: NLL per char is comparable across tokenizers
    em_sub = drng.sample(dv, min(100, len(dv)))
    log = open(out / "log.jsonl", "w"); t0 = time.time()
    print(f"train {len(tr)} dev {len(dv)} vocab {len(vocab)} params {n_params}", flush=True)
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr0 * min(1.0, st / wu) * (1.0 if sp.get("lr_const") else   # lr_const: opt-in (learning pilot 2)
                                                 (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * st / steps))))
        if extra:
            ef = sp.get("extra_frac", 0.5)
            if sp.get("extra_epochs"):           # P2: each found pair seen ~extra_epochs times, capped at ef
                ef = min(ef, sp["extra_epochs"] * len(extra) / (steps * bs))
            exs = [enc(*random.choice(extra if random.random() < ef else tr), vocab) for _ in range(bs)]
        else:                                    # unchanged RNG stream for runs without extra data
            exs = [enc(*random.choice(tr), vocab) for _ in range(bs)]
        if m.loop and sp["loop"].get("rand", True):
            m.set_r(rrng)
        opt.zero_grad()
        # Memory guard (swart, 20 Dec): deep sampled r (up to 2*rbar) OOMs a 0.3 VRAM share. Split the batch into
        # micro-batches with a whole-batch token-sum normalisation, so the gradient equals the full-batch one.
        nmb = 1 if PTR else max(1, math.ceil(m.block_apps() / sp.get("apps_per_mb", 8)))
        if sp.get("mb_sort") and not PTR:        # learning pilots (29 Dec), opt-in: same batch, same whole-batch-normalised
            nmb = max(nmb, int(sp["mb_sort"]))   # gradient; micro-batches are length-sorted contiguous slices (less padding)
        if nmb == 1:
            with torch.autocast(dev.type, dtype=AMP_DTYPE, enabled=dev.type == "cuda"):
                if PTR:
                    ll, nt = ptr_nll(m, exs, dev); loss = -ll / nt
                else:
                    ids, tgt = batchify(exs, dev)
                    loss = F.cross_entropy(m(ids).float().view(-1, len(vocab) + 4), tgt.view(-1), ignore_index=-100)
            scaler.scale(loss).backward()
        else:
            if sp.get("mb_sort"):
                srt = sorted(exs, key=lambda e: len(e[0])); cs = math.ceil(len(srt) / nmb)
                chunks = [srt[i * cs:(i + 1) * cs] for i in range(nmb) if srt[i * cs:(i + 1) * cs]]
            else:
                chunks = [exs[i::nmb] for i in range(nmb)]
            bts = [batchify(c, dev) for c in chunks]
            ntot = sum(int((t != -100).sum()) for _, t in bts); lsum = 0.0
            for ids, tgt in bts:
                with torch.autocast(dev.type, dtype=AMP_DTYPE, enabled=dev.type == "cuda"):
                    l = F.cross_entropy(m(ids).float().view(-1, len(vocab) + 4), tgt.view(-1), ignore_index=-100,
                                        reduction="sum") / ntot
                scaler.scale(l).backward(); lsum += float(l.detach())
            loss = torch.tensor(lsum)
        scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); scaler.step(opt); scaler.update()
        if st % sp.get("eval_every", 5000) == 0 or st == steps:
            m.eval()
            with torch.no_grad(), torch.autocast(dev.type, dtype=AMP_DTYPE, enabled=dev.type == "cuda"):
                tot = n = 0
                for i in range(0, len(dev_b), 64):
                    if PTR:
                        ll, nt = ptr_nll(m, dev_b[i:i + 64], dev); tot -= float(ll); n += nt; continue
                    ids, tgt = batchify(dev_b[i:i + 64], dev)
                    l = F.cross_entropy(m(ids).float().view(-1, len(vocab) + 4), tgt.view(-1), ignore_index=-100,
                                        reduction="sum")
                    tot += float(l); n += int((tgt != -100).sum())
            em = None
            if not PTR and (st % (4 * sp.get("eval_every", 5000)) == 0 or st == steps):
                outs = greedy_batch(m, [g for g, _ in em_sub], vocab, inv, dev)
                em = sum(o == t for o, (_, t) in zip(outs, em_sub)) / len(em_sub)
            m.train()
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "dev_nll_char": round(tot / dev_chars, 4),
                   "dev_nll_tok": round(tot / n, 4), "dev_tok_per_tac": round(n / len(dsub), 2), "dev_em100": em,
                   "s": round(time.time() - t0), **({"amp_scale": scaler.get_scale()} if scaler.is_enabled() else {})}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": sp, "n_params": n_params, "block_apps_eval": m.block_apps(eval_depth=True), "final": rec, "n_train": len(tr), "n_extra": len(extra),
                                                 "train_s": round(time.time() - t0)}, indent=1))


if __name__ == "__main__":
    main()
