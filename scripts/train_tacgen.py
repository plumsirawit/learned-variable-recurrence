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


class TacGen(nn.Module):
    def __init__(self, nv, d=320, L=4, h=8, ffn=1280, maxlen=None):
        maxlen = maxlen or GOAL_MAX + TAC_MAX + 2
        super().__init__()
        self.emb = nn.Embedding(nv, d)
        self.blocks = nn.ModuleList(Block(d, h, ffn) for _ in range(L))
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

    def rope(self, x):
        T = x.shape[-2]
        c, s = self.cos[:T], self.sin[:T]
        x1, x2 = x[..., ::2], x[..., 1::2]
        return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)

    def forward(self, ids, keep=None):
        """keep: optional (B, T) bool of real tokens; masks left padding (bug fix 16 Dec: greedy_batch padding was
        attended to). Each position may attend to itself so pad rows stay finite."""
        x = self.emb(ids)
        mask = None
        if keep is not None:
            T = ids.shape[1]
            cau = torch.ones(T, T, dtype=torch.bool, device=ids.device).tril()
            mask = (cau[None] & keep[:, None, :]) | torch.eye(T, dtype=torch.bool, device=ids.device)[None]
            mask = mask[:, None]
        for b in self.blocks:
            x = b(x, self.rope, mask=mask) if mask is not None else b(x, self.rope)
        return self.head(self.ln(x))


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
        with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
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
    m = TacGen(len(vocab) + 4, d=sp.get("d", 320), L=sp.get("L", 4), h=sp.get("h", 8), ffn=sp.get("ffn", 1280)).to(dev)
    if sp.get("init"):                           # P2: fine-tune from an existing run's weights
        m.load_state_dict(torch.load(Path(sp["init"]) / "weights.pt", map_location=dev))
        vocab_init = json.loads((Path(sp["init"]) / "vocab.json").read_text())
        assert vocab_init == vocab, "init run has a different vocabulary"
    n_params = sum(p.numel() for p in m.parameters())
    lr0, steps, bs, wu = sp.get("lr", 3e-4), sp.get("steps", 50000), sp.get("bs", 64), sp.get("warmup", 1000)
    opt = torch.optim.AdamW(m.parameters(), lr=lr0, betas=(0.9, 0.95), weight_decay=0.01)
    enc_tr = None
    drng = random.Random(7); dsub = drng.sample(dv, min(2000, len(dv)))
    dev_b = [encode(g, t, vocab) for g, t in dsub]
    dev_chars = sum(len(t) + 1 for _, t in dsub)          # tactic chars + EOS: NLL per char is comparable across tokenizers
    em_sub = drng.sample(dv, min(100, len(dv)))
    log = open(out / "log.jsonl", "w"); t0 = time.time()
    print(f"train {len(tr)} dev {len(dv)} vocab {len(vocab)} params {n_params}", flush=True)
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr0 * min(1.0, st / wu) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * st / steps)))
        if extra:
            ef = sp.get("extra_frac", 0.5)
            if sp.get("extra_epochs"):           # P2: each found pair seen ~extra_epochs times, capped at ef
                ef = min(ef, sp["extra_epochs"] * len(extra) / (steps * bs))
            exs = [encode(*random.choice(extra if random.random() < ef else tr), vocab) for _ in range(bs)]
        else:                                    # unchanged RNG stream for runs without extra data
            exs = [encode(*random.choice(tr), vocab) for _ in range(bs)]
        ids, tgt = batchify(exs, dev)
        with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
            loss = F.cross_entropy(m(ids).float().view(-1, len(vocab) + 4), tgt.view(-1), ignore_index=-100)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % sp.get("eval_every", 5000) == 0 or st == steps:
            m.eval()
            with torch.no_grad(), torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                tot = n = 0
                for i in range(0, len(dev_b), 64):
                    ids, tgt = batchify(dev_b[i:i + 64], dev)
                    l = F.cross_entropy(m(ids).float().view(-1, len(vocab) + 4), tgt.view(-1), ignore_index=-100,
                                        reduction="sum")
                    tot += float(l); n += int((tgt != -100).sum())
            em = None
            if st % (4 * sp.get("eval_every", 5000)) == 0 or st == steps:
                outs = greedy_batch(m, [g for g, _ in em_sub], vocab, inv, dev)
                em = sum(o == t for o, (_, t) in zip(outs, em_sub)) / len(em_sub)
            m.train()
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "dev_nll_char": round(tot / dev_chars, 4),
                   "dev_nll_tok": round(tot / n, 4), "dev_tok_per_tac": round(n / len(dsub), 2), "dev_em100": em,
                   "s": round(time.time() - t0)}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": sp, "n_params": n_params, "final": rec, "n_train": len(tr), "n_extra": len(extra),
                                                 "train_s": round(time.time() - t0)}, indent=1))


if __name__ == "__main__":
    main()
