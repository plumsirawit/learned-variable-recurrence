"""C1 diagnosis D2 / D3 scorer on one GPU (Science spec 89d713a7; private outputs, aggregates on stdout).
D2: teacher-forced NLL per tactic token (nats), windows exactly as the bundle's prep.py (newline-joined goals, last
    1,200 chars, SEP, stripped tactic in 192-char chunks, EOS on the last chunk; every tactic token and EOS labelled
    once). fp32 forward in eval mode (EvalPolicy loading). Per pair: (nll_sum, n_tokens).
D3: the C1 search decoder (EvalPolicy.sample's loop: k = 8, temperature 1, row 0 greedy, max 192 tokens), batched
    over states with one torch.Generator per state seeded crc32(f"41|{set}|{index}"). Per state: exact first-token
    entropy, mean per-token NLL of the 8 own samples (entropy rate), distinct share after whitespace normalization;
    the 8 texts are written for the Lean parse check.
Usage: d23_score.py BUNDLE REPO CKPTS.tsv SETDIR OUTDIR [--d2] [--d3]    (CKPTS.tsv: label<TAB>path)"""
import hashlib, json, math, os, sys, time, zlib
import numpy as np, torch
bundle, repo, ck_p, setdir, outdir = sys.argv[1:6]; flags = sys.argv[6:]
sys.path.insert(0, os.path.join(bundle, "code/anc12")); sys.path.insert(0, repo)
from eval_policy import EvalPolicy  # noqa: E402
PAD, SEP, EOS, UNK = 0, 1, 2, 3; GOAL, TACW, K = 1200, 192, 8
dev = torch.device("cuda")

def load(name):
    p = os.path.join(setdir, name)
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else None

def windows(pol, goals, tac):
    g = "\n".join(goals); g = g[-GOAL:] if len(g) > GOAL else g
    gi = pol._ids(g); ti = pol._ids(tac.strip()); n = max(1, (len(ti) + TACW - 1) // TACW); out = []
    for k in range(n):
        ch = ti[k * TACW:(k + 1) * TACW]; last = k == n - 1
        out.append((gi + [SEP] + ch + ([EOS] if last else []), len(gi) + 1))
    return out

@torch.no_grad()
def nll_set(pol, recs, bs=64):
    W = [(i, seq, p) for i, r in enumerate(recs) for seq, p in windows(pol, r["g"], r["t"])]
    order = sorted(range(len(W)), key=lambda j: len(W[j][1]))
    s = np.zeros(len(recs)); n = np.zeros(len(recs), dtype=np.int64)
    for b0 in range(0, len(order), bs):
        idx = order[b0:b0 + bs]; T = max(len(W[j][1]) for j in idx)
        ids = torch.full((len(idx), T), PAD, dtype=torch.long)
        for r, j in enumerate(idx):
            ids[r, :len(W[j][1])] = torch.tensor(W[j][1])
        lp = torch.log_softmax(pol.m(ids.to(dev)).float(), -1)
        for r, j in enumerate(idx):
            i, seq, p = W[j]; L = len(seq)
            tgt = torch.tensor(seq[p:], device=dev)
            v = lp[r, p - 1:L - 1].gather(1, tgt[:, None])[:, 0]
            s[i] -= float(v.sum()); n[i] += L - p
    return s, n

@torch.no_grad()
def batch_check(pol, recs):
    """padded batch vs single-sequence forward on 8 windows: max |diff| of per-window NLL"""
    one = [nll_set(pol, [r], bs=1)[0][0] for r in recs[:8]]; many = nll_set(pol, recs[:8], bs=8)[0]
    return float(max(abs(a - b) for a, b in zip(one, many)))

# ---- cached incremental decoder: the frozen model's own weights applied in the model's order (computational
# change only; logits checked against the full forward on real sequences before use) ----
import torch.nn.functional as F
def program(pol):
    m = pol.m
    if pol.arm.startswith("D"):
        return [("b", i) for i in range(len(m.blocks))]
    if pol.arm.startswith("R"):
        return [("b", 0)] + [("b", 1), ("b", 2), ("ln", None)] * 3 + [("b", 3)]
    raise ValueError(pol.arm)

def rope_at(m, x, pos):          # x (B,h,T,hd), pos (B,T) absolute positions
    c, s = m.cos[pos][:, None], m.sin[pos][:, None]
    x1, x2 = x[..., ::2], x[..., 1::2]
    return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)

def run(pol, x, pos, mask, cache, prog):
    m = pol.m; ci = 0
    for kind, i in prog:
        if kind == "ln":
            x = m.loop_ln(x); continue
        b = m.blocks[i]; B, T, D = x.shape
        q, k, v = b.qkv(b.ln1(x)).view(B, T, 3, b.h, D // b.h).permute(2, 0, 3, 1, 4)
        q, k = rope_at(m, q, pos), rope_at(m, k, pos)
        if cache is not None:                 # cache = {"n": filled length, "kv": [[K, V], ...] preallocated}
            n0 = cache["n"]
            if len(cache["kv"]) <= ci:
                Kb = torch.empty(B, b.h, cache["cap"], D // b.h, device=x.device, dtype=k.dtype); Vb = torch.empty_like(Kb)
                cache["kv"].append([Kb, Vb])
            Kb, Vb = cache["kv"][ci]
            Kb[:, :, n0:n0 + T] = k; Vb[:, :, n0:n0 + T] = v
            k, v = Kb[:, :, :n0 + T], Vb[:, :, :n0 + T]
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        x = x + b.o(y.transpose(1, 2).reshape(B, T, D)); x = x + b.f2(F.gelu(b.f1(b.ln2(x)))); ci += 1
    return m.head(m.ln(x))

@torch.no_grad()
def d3_set(pol, recs, setname, bs=32, check=False):
    prog = program(pol); out = [None] * len(recs); maxdiff = 0.0
    prompts_all = []
    for r in recs:
        g = "\n".join(r["g"]); g = g[-GOAL:] if len(g) > GOAL else g
        prompts_all.append(pol._ids(g) + [SEP])
    order = sorted(range(len(recs)), key=lambda q: len(prompts_all[q]))
    for b0 in range(0, len(order), bs):
        idxs = order[b0:b0 + bs]; S = len(idxs); N = S * K
        P = [prompts_all[q] for q in idxs]; Tp = max(len(p) for p in P)
        ids = torch.full((S, Tp), PAD, dtype=torch.long, device=dev); off = []
        for j, p in enumerate(P):
            ids[j, Tp - len(p):] = torch.tensor(p, device=dev); off.append(Tp - len(p))
        off_t = torch.tensor(off, device=dev)
        pos = (torch.arange(Tp, device=dev)[None] - off_t[:, None]).clamp(min=0)
        real = torch.arange(Tp, device=dev)[None] >= off_t[:, None]
        allowed = torch.ones(Tp, Tp, dtype=torch.bool, device=dev).tril()[None] & real[:, None, :]
        allowed = (allowed | torch.eye(Tp, dtype=torch.bool, device=dev)[None])[:, None]
        pre = {"n": 0, "cap": Tp, "kv": []}
        logits = run(pol, pol.m.emb(ids), pos, allowed, pre, prog)[:, -1].float()      # (S, V)
        cache = {"n": Tp, "cap": Tp + TACW, "kv": []}
        for kk, vv in pre["kv"]:
            Kb = torch.empty(N, kk.shape[1], Tp + TACW, kk.shape[3], device=dev, dtype=kk.dtype); Vb = torch.empty_like(Kb)
            Kb[:, :, :Tp] = kk.repeat_interleave(K, 0); Vb[:, :, :Tp] = vv.repeat_interleave(K, 0)
            cache["kv"].append([Kb, Vb])
        del pre
        keymask = real.repeat_interleave(K, 0)                                             # (N, Tp)
        nextpos = torch.tensor([len(p) for p in P], device=dev).repeat_interleave(K)
        logits = logits.repeat_interleave(K, 0)
        gens = [torch.Generator(device=dev).manual_seed(zlib.crc32(f"41|{setname}|{q}".encode())) for q in idxs]
        lp = torch.zeros(N, device=dev); nt = torch.zeros(N, device=dev)
        done = torch.zeros(N, dtype=torch.bool, device=dev); toks = []
        logp0 = torch.log_softmax(logits, -1); H0 = -(logp0.exp() * logp0).sum(-1).view(S, K)[:, 0]
        hist = []
        for step in range(TACW):
            logp = torch.log_softmax(logits, -1)
            probs = torch.softmax(logits, -1).view(S, K, -1)
            nxt = torch.stack([torch.multinomial(probs[j], 1, generator=gens[j])[:, 0] for j in range(S)])
            nxt[:, 0] = logp.view(S, K, -1)[:, 0].argmax(-1); nxt = nxt.view(N)
            nxt = torch.where(done, torch.full_like(nxt, EOS), nxt)
            lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0]); nt += (~done).float()
            toks.append(nxt.clone()); hist.append(logits[:2].clone() if (check and b0 == 0 and step < 4) else None)
            done |= nxt == EOS
            if bool(done.all()):
                break
            keymask = torch.cat([keymask, torch.ones(N, 1, dtype=torch.bool, device=dev)], 1)
            logits = run(pol, pol.m.emb(nxt[:, None]), nextpos[:, None], keymask[:, None, None, :], cache, prog)[:, -1].float()
            cache["n"] += 1; nextpos = nextpos + 1
        if check and b0 == 0:                     # cached vs full forward on the real sequences of rows 0 and 1
            seqs = torch.stack(toks, 1)
            for row in range(2):
                for st, hl in enumerate(hist[:4]):
                    if hl is None:
                        continue
                    full = torch.tensor(P[0] + seqs[row, :st].tolist(), device=dev)[None]
                    ref = pol.m(full)[:, -1].float()[0]
                    maxdiff = max(maxdiff, float((ref - hl[row]).abs().max()))
        rows = torch.stack(toks, 1).tolist(); er = (-lp / nt.clamp(min=1)).view(S, K).tolist()
        for j, q in enumerate(idxs):
            texts = []
            for r in rows[j * K:(j + 1) * K]:
                body = r[:r.index(EOS)] if EOS in r else r
                texts.append("".join(pol.inv.get(t, "\ufffd") if t >= 4 else "\ufffd" for t in body))
            norm = {" ".join(x.split()) for x in texts}
            out[q] = {"h0": float(H0[j]), "er": sum(er[j]) / K, "distinct": len(norm) / K, "texts": texts}
    return out, maxdiff

os.makedirs(outdir, exist_ok=True)
cks = [l.rstrip("\n").split("\t") for l in open(ck_p) if l.strip()]
sets2 = {n: load(f"{n}.jsonl") for n in ("d2_slice", "d2_ref")} if "--d2" in flags else {}
sets3 = {n: load(f"{n}.jsonl") for n in ("d3_train", "d3_post")} if "--d3" in flags else {}
summary = []
for label, path in cks:
    t0 = time.time(); pol = EvalPolicy(path, device="cuda")
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    row = {"label": label, "sha256_16": sha[:16], "arm": pol.arm}
    for n, recs in sets2.items():
        if not recs:
            continue
        if "batch_check" not in row:
            row["batch_check_maxdiff"] = batch_check(pol, recs)
        s, c = nll_set(pol, recs)
        np.savez(os.path.join(outdir, f"{n}__{label}.npz"), s=s, n=c); os.chmod(os.path.join(outdir, f"{n}__{label}.npz"), 0o600)
        row[f"{n}_nll_per_token"] = round(float(s.sum() / c.sum()), 6); row[f"{n}_tokens"] = int(c.sum())
    for n, recs in sets3.items():
        if not recs:
            continue
        res, md = d3_set(pol, recs, n, check=True)
        row[f"{n}_cache_check_maxdiff"] = md
        p = os.path.join(outdir, f"{n}__{label}.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for r in res:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.chmod(p, 0o600)
        row[f"{n}_h0"] = round(float(np.mean([r["h0"] for r in res])), 5)
        row[f"{n}_entropy_rate"] = round(float(np.mean([r["er"] for r in res])), 5)
        row[f"{n}_distinct"] = round(float(np.mean([r["distinct"] for r in res])), 5)
    row["wall_s"] = round(time.time() - t0, 1); summary.append(row)
    print(json.dumps(row), flush=True)
json.dump(summary, open(os.path.join(outdir, "summary.json"), "w"), indent=1)
