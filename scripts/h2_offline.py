#!/usr/bin/env python3
"""H2 offline pilot (track C): how many failing Lean calls can a cheap pre-filter skip while keeping most
applicable tactics? Data: P2 round-2 attempt records (scripts/fail_extract.py), harness-v1 "phantom" failures
(unknown constant not named by the tactic) removed. Split by file (80/20, hashed). Filters compared, each at a
threshold that keeps a fixed share of applicable tactics (recall 0.95 / 0.99):
  logp      : the policy's own log-probability (free);
  lexical   : drop tactics naming an identifier that exists nowhere in the exported names, the goal, or as a
              local binder (recall is whatever it is, no threshold);
  learned   : logistic regression on hashed tactic/goal features + logp (CPU, torch).
Usage: h2_offline.py TRACK [max_records]   (TRACK = atomic | auto)
"""
import gzip
import json
import re
import sys
import zlib

import torch

TR = sys.argv[1]
MAXN = int(sys.argv[2]) if len(sys.argv) > 2 else 400000
D = 1 << 20
ID = re.compile(r"[A-Za-z_][\w.'?!]*")
UNK = re.compile(r"Unknown (identifier|constant) `([^`]+)`")


def h(s):
    return zlib.crc32(s.encode()) % D


def feats(r):
    tac, goal = r["tac"], r["goal"]
    toks = tac.split()
    f = [h("head:" + (toks[0] if toks else ""))]
    f += [h("tok:" + t) for t in ID.findall(tac)]
    f += [h("bi:" + a + "|" + b) for a, b in zip(toks, toks[1:])]
    concl = goal.split("⊢")[-1]
    hyps = set(re.findall(r"^(\S+) :", goal, re.M))
    for t in ID.findall(tac):
        f.append(h("inhyp:%d" % (t in hyps)))
        f.append(h("ingoal:%d" % (t in goal)))
        f.append(h("head_x_tokgoal:" + (toks[0] if toks else "") + "|%d" % (t in concl)))
    for t in set(ID.findall(concl)[:40]):
        f.append(h("g:" + t))
        f.append(h("hx:" + (toks[0] if toks else "") + "|" + t))
    f.append(h("depth:%d" % min(r["depth"], 6)))
    f.append(h("ntok:%d" % min(len(toks), 8)))
    return f


names, suf = set(), set()
for l in open("/tmp/lvr-spongn/premises/premises_all.jsonl"):
    n = json.loads(l)["name"]; names.add(n); p = n.split(".")
    for i in range(len(p)):
        suf.add(".".join(p[i:]))

KW = set("at with using only by fun at h this rfl _ <;> ← generalizing to from in".split())


BINDERS = re.compile(r"\b(?:intro|intros|rintro|obtain|rcases|cases'|induction'|with|at|generalizing|as|set|ext|funext|by_cases|by_contra|refine'|use|fun|λ)\b([^\[\]:=,]*)")
TERM_TACS = {"exact", "apply", "refine", "rw", "rwa", "simp", "simp_all", "simpa", "nth_rw", "erw", "convert",
             "have", "calc", "linarith", "nlinarith", "positivity", "field_simp", "norm_num", "unfold", "dsimp",
             "specialize", "trans", "exact_mod_cast", "push_cast", "rewrite", "simp_rw", "grind", "aesop"}


def lexical_drop(r):
    """Drop only when a term argument names an identifier that exists nowhere: not an exported name (any
    namespace suffix), not in the goal (hypotheses/binders), not a name the tactic itself binds."""
    tac, goal = r["tac"], r["goal"]
    toks = tac.split()
    if not toks or toks[0] not in TERM_TACS:
        return False
    bound = set(ID.findall(" ".join(m.group(1) for m in BINDERS.finditer(tac))))
    for t in ID.findall(" ".join(toks[1:])):
        base = t.rstrip("'?!")
        if t in KW or t in bound or t in TERM_TACS or len(base) <= 2:
            continue
        if t in goal or t in suf or base in suf or t.split(".")[-1] in suf or base.split(".")[0] in goal:
            continue
        return True
    return False


X, Y, LP, LEX, SPL = [], [], [], [], []
n_ph = 0
for l in gzip.open(f"/tmp/lvr-spongn/trackC/r2_{TR}_attempts.jsonl.gz", "rt"):
    r = json.loads(l)
    if not r["ok"]:
        m = UNK.search(r.get("msg", ""))
        if m and m.group(2) not in r["tac"] and m.group(2).split(".")[-1] not in r["tac"]:
            n_ph += 1; continue
    X.append(feats(r)); Y.append(float(r["ok"])); LP.append(r["logp"]); LEX.append(lexical_drop(r))
    SPL.append(zlib.crc32(r["file"].encode()) % 5 == 0)
    if len(Y) >= MAXN:
        break
print(f"{TR}: {len(Y)} records (phantom removed {n_ph}), applicable {sum(Y)/len(Y):.3f}", flush=True)

Y = torch.tensor(Y); LP = torch.tensor(LP); LEX = torch.tensor(LEX); TE = torch.tensor(SPL)
off = torch.tensor([0] + [len(x) for x in X]).cumsum(0)[:-1]
flat = torch.tensor([i for x in X for i in x])
emb = torch.nn.EmbeddingBag(D, 1, mode="sum"); emb.weight.data.zero_()
w_lp = torch.zeros(1, requires_grad=True); b = torch.zeros(1, requires_grad=True)
opt = torch.optim.Adam(list(emb.parameters()) + [w_lp, b], lr=0.02)
lens = torch.tensor([len(x) for x in X])
tr_idx = (~TE).nonzero().squeeze(1)


def logits(idx):
    o = off[idx]; ln = lens[idx]
    rows = torch.cat([flat[o[i]:o[i] + ln[i]] for i in range(len(idx))])
    offs = torch.cat([torch.zeros(1, dtype=torch.long), ln.cumsum(0)[:-1]])
    return emb(rows, offs).squeeze(1) + w_lp * LP[idx] + b


torch.manual_seed(0)
for ep in range(3):
    perm = tr_idx[torch.randperm(len(tr_idx))]
    for s in range(0, len(perm), 4096):
        idx = perm[s:s + 4096]
        loss = torch.nn.functional.binary_cross_entropy_with_logits(logits(idx), Y[idx])
        loss = loss + 1e-6 * emb.weight.pow(2).sum()
        opt.zero_grad(); loss.backward(); opt.step()
    print(" epoch", ep, "loss", round(loss.item(), 4), flush=True)

te_idx = TE.nonzero().squeeze(1)
with torch.no_grad():
    sc = torch.cat([logits(te_idx[s:s + 8192]) for s in range(0, len(te_idx), 8192)])
y = Y[te_idx]; lp = LP[te_idx]; lex = LEX[te_idx]
pos, neg = y == 1, y == 0
print(f" test: {len(y)} records, {int(pos.sum())} applicable, {int(neg.sum())} failing")


def at_recall(score, rec):
    thr = torch.quantile(score[pos], 1 - rec)
    keep = score >= thr
    return (~keep & neg).sum().item() / neg.sum().item()


def auc(score):
    sp, sn = score[pos], score[neg]
    sn = sn[torch.randperm(len(sn))[:20000]]
    return (sp[:, None] > sn[None, :]).float().mean().item()


out = {"track": TR, "n_test": len(y), "applicable": int(pos.sum()), "phantom_removed": n_ph,
       "lexical": {"recall": 1 - (lex & pos).sum().item() / pos.sum().item(),
                   "failing_skipped": (lex & neg).sum().item() / neg.sum().item()}}
for nm, s in [("logp", lp), ("learned", sc)]:
    out[nm] = {"auc": round(auc(s), 4), "skip@r95": round(at_recall(s, 0.95), 4), "skip@r99": round(at_recall(s, 0.99), 4)}
print(json.dumps(out))
open(f"/tmp/lvr-spongn/trackC/h2_offline_{TR}.json", "w").write(json.dumps(out, indent=1))
