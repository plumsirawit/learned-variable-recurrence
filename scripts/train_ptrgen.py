#!/usr/bin/env python3
"""Q3b: pointer-generator tactic model (plan_review3.md). The model copies premise and hypothesis names instead
of spelling them character by character.

Context: goal (tail-truncated to goal_max chars) + "\n⊣ " + candidate names separated by spaces. Candidates are:
- the top-K retrieved theorem names (full names; scripts/retrieve_premises.py);
- the local hypothesis names parsed from the goal (scripts/premise_labels.local_names).

Target: the tactic, with every identifier that refers to a candidate replaced by a pointer.
- Premise mentions (written in any suffix form) are copied as the candidate's full name, which is valid Lean.
- Local-hypothesis roots are copied as written; dotted projections after them (h.symm, h.1) are spelled.

Decoding: at each step the head scores [chars ∪ candidates]. Choosing candidate i appends its name's characters
(forced); positions inside a copied name carry no loss. One pointer decision replaces up to ~40 spelled characters.

Backbone: the char-level decoder of train_tacgen.py (d320 L4). The added pointer projections are 2 d×d/2
matrices (+0.2M, disclosed).
Spec: as train_tacgen, plus K (default 32), goal_max (default 1000), n_local (default 24).
Output: /tmp/lvr-spongn/runs_m4/<name>/{weights.pt, vocab.json, log.jsonl, result.json}."""
import gzip
import json
import math
import os
import random
import re
import sys
import time
from pathlib import Path

SPEC = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("{") else {}
if SPEC.get("device", "cuda") == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent))
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402
import train_tacgen as TG  # noqa: E402
from premise_labels import local_names  # noqa: E402

DS = Path("/tmp/lvr-spongn/mathlib_ds"); ROOT = Path("/tmp/lvr-spongn/runs_m4")
IDENT = re.compile(r"(?<![\w.'])([A-Za-z_][\w'!?₀-₉]*(?:\.[A-Za-z_][\w'!?₀-₉]*)*)")
TAC_MAX = 256                                    # target length after expanding copied names


def ctx_maxlen(sp):
    """Upper bound on sequence length: goal + K premise names (<=160 chars) + local names (<=40) + target."""
    return sp.get("goal_max", 1000) + 4 + sp.get("K", 32) * 161 + sp.get("n_local", 24) * 41 + TAC_MAX + 8


def build_context(goal, cands, goal_max):
    """Context string and, per candidate, the char index of its last character."""
    tail = "\n⊣ " + " ".join(cands)
    g = goal[-goal_max:]
    ctx = g + tail
    ends, pos = [], len(g) + 3
    for c in cands:
        ends.append(pos + len(c) - 1); pos += len(c) + 1
    return ctx, ends


def candidates(goal, ret_names, K, n_local):
    loc = [n for n in dict.fromkeys(local_names(goal)) if re.fullmatch(r"[A-Za-z_][\w'₀-₉]*", n) and len(n) <= 40][:n_local]
    prem = [n for n in ret_names[:K] if n not in loc and len(n) <= 160]
    return prem + loc, len(prem)


def target_segments(tac, cands, n_prem, gold=()):
    """[(kind, payload)]: ('c', text) spelled, ('p', i) copy candidate i.
    A premise is copied only if it is a labelled premise of this tactic (scripts/premise_labels.py resolution)
    and among the candidates. Its written suffix forms in the tactic are then replaced. Local hypothesis roots
    are copied when the token is not a tactic keyword."""
    full = {c: i for i, c in enumerate(cands[:n_prem]) if c in set(gold)}
    nref = {}                                    # written suffix -> number of labelled premises it could denote
    for g in gold:
        parts = g.split(".")
        for j in range(len(parts)):
            nref[".".join(parts[j:])] = nref.get(".".join(parts[j:]), 0) + 1
    suffix = {}
    for c, i in full.items():
        parts = c.split(".")
        for j in range(len(parts)):
            sfx = ".".join(parts[j:])
            if nref.get(sfx, 0) == 1:              # ambiguous resolutions are spelled, never copied as a full name
                suffix.setdefault(sfx, i)
    local = {c: n_prem + i for i, c in enumerate(cands[n_prem:])}
    segs, last = [], 0
    for m in IDENT.finditer(tac):
        t = m.group(1); i = None; rest = ""
        if t in _SKIP or (m.start() == 0):
            continue
        if t in suffix:
            i = suffix[t]
        else:
            root, _, tail = t.partition(".")
            if root in local:
                i, rest = local[root], ("." + tail if tail else "")
        if i is None:
            continue
        if m.start() > last:
            segs.append(("c", tac[last:m.start()]))
        segs.append(("p", i))
        if rest:
            segs.append(("c", rest))
        last = m.end()
    if last < len(tac):
        segs.append(("c", tac[last:]))
    return segs


_SKIP = set()


def _init_skip():
    import premise_labels as PL
    import mathlib_dataset as MD
    _SKIP.update(PL.KEYWORDS, MD.ATOMIC, MD.AUTO, {"at", "using", "with", "fun", "only", "generalizing", "in"})


def encode_example(goal, tac, ret_names, vocab, sp, gold=()):
    if not _SKIP:
        _init_skip()
    cands, n_prem = candidates(goal, ret_names, sp.get("K", 32), sp.get("n_local", 24))
    ctx, ends = build_context(goal, cands, sp.get("goal_max", 1000))
    ids = [vocab.get(ch, TG.UNK) for ch in ctx] + [TG.SEP]
    start = len(ids)
    tgt = []                                     # per target position: (input char id, label) label=char id | ("p", i) | None
    for kind, x in (target_segments(tac, cands, n_prem, gold) if tac is not None else []):
        if kind == "c":
            for ch in x:
                tgt.append((vocab.get(ch, TG.UNK), vocab.get(ch, TG.UNK)))
        else:
            name = cands[x]
            for j, ch in enumerate(name):
                tgt.append((vocab.get(ch, TG.UNK), ("p", x) if j == 0 else None))
    if tac is not None:
        tgt.append((TG.EOS, TG.EOS))
    return {"ids": ids, "start": start, "ends": ends, "cands": cands, "tgt": tgt[:TAC_MAX]}


class PtrGen(nn.Module):
    def __init__(self, nv, d=320, L=4, h=8, ffn=1280, maxlen=1400):
        super().__init__()
        self.core = TG.TacGen(nv, d=d, L=L, h=h, ffn=ffn, maxlen=maxlen)
        self.q = nn.Linear(d, d // 2, bias=False); self.k = nn.Linear(d, d // 2, bias=False)
        for lin in (self.q, self.k):
            nn.init.normal_(lin.weight, std=0.02)

    def forward(self, ids, ends, cmask):
        """ids (B,T); ends (B,C) context positions; cmask (B,C). Returns char logits (B,T,V) and ptr logits (B,T,C)."""
        c = self.core
        x = c.emb(ids)
        for b in c.blocks:
            x = b(x, c.rope)
        x = c.ln(x)
        chars = c.head(x)
        kv = self.k(x.gather(1, ends[..., None].expand(-1, -1, x.shape[-1])))     # (B,C,d/2)
        ptr = torch.einsum("btd,bcd->btc", self.q(x), kv) / math.sqrt(kv.shape[-1])
        ptr = ptr.masked_fill(~cmask[:, None, :], -1e4)
        return chars, ptr


def collate(exs, dev, nv):
    """Teacher-forced batch. Label space: chars [0, nv) then pointers [nv, nv+C)."""
    seqs = [e["ids"] + [t[0] for t in e["tgt"]] for e in exs]
    T = max(len(s) for s in seqs); C = max(1, max(len(e["ends"]) for e in exs))
    ids = torch.full((len(exs), T), TG.PAD, dtype=torch.long)
    lab = torch.full((len(exs), T), -100, dtype=torch.long)
    ends = torch.zeros((len(exs), C), dtype=torch.long); cm = torch.zeros((len(exs), C), dtype=torch.bool)
    for b, (e, s) in enumerate(zip(exs, seqs)):
        ids[b, :len(s)] = torch.tensor(s)
        ends[b, :len(e["ends"])] = torch.tensor(e["ends"]); cm[b, :len(e["ends"])] = True
        for j, (_, y) in enumerate(e["tgt"]):
            p = e["start"] - 1 + j                # the position whose output predicts target j
            if y is None:
                continue
            lab[b, p] = nv + y[1] if isinstance(y, tuple) else y
    return ids.to(dev), lab.to(dev), ends.to(dev), cm.to(dev)


def loss_fn(m, batch, nv):
    ids, lab, ends, cm = batch
    with torch.autocast(ids.device.type, dtype=torch.bfloat16, enabled=ids.device.type == "cuda"):
        chars, ptr = m(ids, ends, cm)
    logits = torch.cat([chars.float(), ptr.float()], -1)
    l = F.cross_entropy(logits.view(-1, logits.shape[-1]), lab.view(-1), ignore_index=-100, reduction="none").view(lab.shape)
    isp = lab >= nv
    n = (lab != -100)
    return l.sum() / n.sum(), (l * isp).sum() / isp.sum().clamp(min=1), (logits.argmax(-1) == lab)[isp].float().mean()


@torch.no_grad()
def sample(m, ex, vocab, inv, nv, dev, k=8, temp=1.0, maxt=TAC_MAX, greedy_row=True):
    """k tactics from one encoded context (ex from encode_example with tac=None); returns [(tactic, logp)]."""
    ends = torch.tensor([ex["ends"] or [0]] * k, device=dev)
    cm = torch.tensor([[True] * len(ex["ends"]) or [False]] * k, device=dev)
    rows = [list(ex["ids"]) for _ in range(k)]
    outs = [[] for _ in range(k)]; lp = [0.0] * k; done = [False] * k
    steps = 0
    while not all(done) and steps < maxt:
        steps += 1
        T = max(len(r) for r in rows)
        ids = torch.tensor([r + [TG.PAD] * (T - len(r)) for r in rows], device=dev)
        last = torch.tensor([len(r) - 1 for r in rows], device=dev)
        with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
            chars, ptr = m(ids, ends, cm)
        lg = torch.cat([chars.float(), ptr.float()], -1)[torch.arange(k, device=dev), last]
        logp = torch.log_softmax(lg, -1)
        pick = torch.multinomial(torch.softmax(lg / temp, -1), 1)[:, 0]
        if greedy_row:
            pick[0] = logp[0].argmax()
        for b in range(k):
            if done[b]:
                continue
            y = int(pick[b]); lp[b] += float(logp[b, y])
            if y == TG.EOS:
                done[b] = True; continue
            if y >= nv:
                name = ex["cands"][y - nv]
                outs[b].append(name); rows[b].extend(vocab.get(ch, TG.UNK) for ch in name)
            else:
                outs[b].append(inv.get(y, "?")); rows[b].append(y)
            if len("".join(outs[b])) >= maxt:
                done[b] = True
    res = {}
    for o, l, d in zip(outs, lp, done):
        t = "".join(o).strip()
        if d and t and (t not in res or res[t] < l):
            res[t] = l
    return sorted(res.items(), key=lambda x: -x[1])


def load(split, sp, vocab):
    out = []
    rf = gzip.open(DS / f"{split}_{sp.get('retriever', 'ret_v0')}.jsonl.gz", "rt")
    lf = gzip.open(DS / f"{split}_premises.jsonl.gz", "rt")
    with gzip.open(DS / f"{split}.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line); ret = json.loads(next(rf)); gold = json.loads(next(lf))["thms"]
            tac = r["tactic"].strip()
            if not tac or not r["goal"].strip() or len(tac) > 192:
                continue
            if sp["track"] == "atomic" and (r["cls"] != "atomic" or (sp.get("strict", True) and not TG.strict_atomic(tac))):
                continue
            out.append((r["goal"], tac, ret, gold))
    return out


def main():
    sp = SPEC
    random.seed(sp["seed"]); torch.manual_seed(sp["seed"])
    dev = torch.device(sp.get("device", "cuda"))
    out = ROOT / sp["name"]; out.mkdir(parents=True, exist_ok=True)
    vocab = json.loads((ROOT / "vocab.json").read_text()); inv = {i: c for c, i in vocab.items()}
    (out / "vocab.json").write_text(json.dumps(vocab))
    nv = len(vocab) + 4
    tr = load("train", sp, vocab); dv = load("dev", sp, vocab)
    random.Random(0).shuffle(dv)
    dev_ex = [encode_example(g, t, r, vocab, sp, gd) for g, t, r, gd in dv[:512]]
    m = PtrGen(nv, d=sp.get("d", 320), L=sp.get("L", 4), h=sp.get("h", 8), ffn=sp.get("ffn", 1280),
               maxlen=ctx_maxlen(sp)).to(dev)
    n_params = sum(p.numel() for p in m.parameters())
    cov = sum(any(isinstance(y, tuple) for _, y in e["tgt"]) for e in dev_ex) / len(dev_ex)
    print(f"train {len(tr)} dev {len(dv)} params {n_params} dev records with >=1 pointer target {cov:.3f}", flush=True)
    opt = torch.optim.AdamW(m.parameters(), lr=sp.get("lr", 3e-4), weight_decay=0.01, betas=(0.9, 0.95))
    steps, bs, warm = sp.get("steps", 30000), sp.get("bs", 64), sp.get("warmup", 1000)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(1, s / steps))))
    log = open(out / "log.jsonl", "a"); t0 = time.time()
    pool = []
    for st in range(1, steps + 1):
        if sp.get("bucket"):                       # length bucketing: 16 batches drawn at once, sorted by length
            if not pool:
                big = [(lambda g, t, r, gd: encode_example(g, t, r, vocab, sp, gd))(*random.choice(tr)) for _ in range(bs * 16)]
                big.sort(key=lambda e: len(e["ids"]) + len(e["tgt"]))
                pool = [big[i:i + bs] for i in range(0, len(big), bs)]; random.shuffle(pool)
            exs = pool.pop()
        else:
            exs = [(lambda g, t, r, gd: encode_example(g, t, r, vocab, sp, gd))(*random.choice(tr)) for _ in range(bs)]
        if st == 50:
            print(f"timing: 50 steps in {time.time() - t0:.1f}s", flush=True)
        loss, _, _ = loss_fn(m, collate(exs, dev, nv), nv)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); sched.step()
        if st % sp.get("eval_every", 5000) == 0 or st == steps:
            m.eval()
            with torch.no_grad():
                ls, lps, accs = [], [], []
                for i in range(0, len(dev_ex), 32):
                    l, lp_, acc = loss_fn(m, collate(dev_ex[i:i + 32], dev, nv), nv)
                    ls.append(l.item()); lps.append(lp_.item()); accs.append(acc.item())
            m.train()
            rec = {"step": st, "loss": round(loss.item(), 4), "dev_nll_tok": round(sum(ls) / len(ls), 4),
                   "dev_ptr_nll": round(sum(lps) / len(lps), 4), "dev_ptr_acc": round(sum(accs) / len(accs), 4),
                   "s": round(time.time() - t0)}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(rec, flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": sp, "n_params": n_params, "train_s": round(time.time() - t0),
                                                 "dev_ptr_coverage": cov}, indent=1))


if __name__ == "__main__":
    main()
