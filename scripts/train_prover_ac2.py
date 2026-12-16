#!/usr/bin/env python3
"""Stage-2 runner (superset of train_prover_ac.py, which stays frozen for stage 1): adds spec "ei" (verified expert
iteration with a level curriculum), "demo_k", "init", "lr", and proofs.jsonl dumping.
LVR-Prover v1, M2: policies for the AC-monoid Lean domain (lvr/prover_ac.py), imitation of exact BFS labels.

State = goal lhs = rhs (binary trees over n distinct atoms). Action = (lhs internal node, lemma in {comm,
assocR, assocL}); structurally illegal actions are masked (assoc needs an internal child). The goal closes when
lhs = rhs (Lean's conv/rfl), so there is no HALT. Loss: -log sum over optimal actions (set-valued).
Arms (spec "arm"), all 4 distinct blocks, d 192, 6 heads, FFN 880 (~1.95M) unless "d"/"ffn"/"h" given:
  TXT     conventional baseline: transformer over the goal *text* (Lean infix tokens; atom names drawn at random
          from a 12-name vocabulary each sample, so larger n uses seen names), global attention + RoPE; pointer =
          the lhs '*' token of each node.
  GR      graph encoder over both trees: nodes = lhs/rhs internal nodes and leaves (atoms anonymous; identical atoms
          linked by a cross edge), attention restricted to <= 2 hops with a learned bias per relation
          (self, parent->l/r child, child->parent, cross-atom, 2-hop), plus 4 global tokens.
  GRfull  as GR but every pair may attend (pairs beyond 2 hops share one 'far' bias): isolates locality.
  GRloop  as GR but encoder + 2-block shared core x r (spec "r", default 6) + decoder: recurrence ablation.
  (spec "nb": number of untied blocks for TXT/GR/GRfull, default 4; nb = 14 matches GRloop's 14 applications.)
Evaluation (Python simulator, exact; legal moves only): act, opt (greedy closes in exactly d), solve (<= 2d + 4),
beam4_opt. Test greedy proofs are replayed in Lean (`lean_ok` = fraction of claimed solves that Lean accepts).
Usage: train_prover_ac.py '<json spec>'  spec: name, seed, arm, steps, [nmin 4, nmax 6, dmax 6, device, eval, ...]"""
import collections
import json
import multiprocessing as mp
import os
import pickle
import random
import sys
import time
from pathlib import Path

SPEC = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("{") else {}
if SPEC.get("device", "cpu") == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import models as M  # noqa: E402
from lvr import prover_ac as A  # noqa: E402

ROOT = Path("/tmp/lvr-spongn")
CACHE = ROOT / "prover_cache"
TEST_SEED = 20261218
EVAL = [[6, 2], [6, 4], [6, 6], [6, 8], [6, 10], [7, 4], [7, 6], [8, 4], [8, 6], [10, 4]]
NAMES = 12
# relations
R_MASK, R_SELF, R_PL, R_PR, R_LP, R_RP, R_CROSS, R_2HOP, R_FAR, R_NG, R_GN, R_GG = range(12)
# graph node types
T_LI, T_LL, T_RI, T_RL, T_G = range(5)
# text tokens: 0 pad, 1 '(', 2 ')', 3 '*', 4 '=', 5.. names
TXT_V = 5 + NAMES


# ---------------- featurisation (pure Python; runs in data workers) ----------------
def graph_feats(u, t, n_glob, full):
    """node types [N], relation matrix [N, N] (incl. globals), lhs internal node order (preorder paths)."""
    types, edges, paths = [], [], []
    leaf_of = [{}, {}]

    def walk(tr, side, path, parent, which):
        idx = len(types)
        if isinstance(tr, int):
            types.append(T_LL if side == 0 else T_RL)
            leaf_of[side][tr] = idx
        else:
            types.append(T_LI if side == 0 else T_RI)
            if side == 0:
                paths.append(path)
        if parent is not None:
            edges.append((parent, idx, R_PL if which == "l" else R_PR))
            edges.append((idx, parent, R_LP if which == "l" else R_RP))
        if not isinstance(tr, int):
            walk(tr[0], side, path + "l", idx, "l")
            walk(tr[1], side, path + "r", idx, "r")

    walk(u, 0, "", None, None)
    walk(t, 1, "", None, None)
    N = len(types)
    for a, i in leaf_of[0].items():
        j = leaf_of[1][a]
        edges.append((i, j, R_CROSS)); edges.append((j, i, R_CROSS))
    rel = np.full((N + n_glob, N + n_glob), R_FAR if full else R_MASK, dtype=np.int64)
    adj = [[] for _ in range(N)]
    for i, j, r in edges:
        rel[i, j] = r
        adj[i].append(j)
    for i in range(N):                                   # 2-hop pairs not already direct
        for j in adj[i]:
            for k in adj[j]:
                if k != i and rel[i, k] in (R_MASK, R_FAR):
                    rel[i, k] = R_2HOP
        rel[i, i] = R_SELF
    if n_glob:
        rel[:N, N:] = R_NG; rel[N:, :N] = R_GN; rel[N:, N:] = R_GG
        types = types + [T_G] * n_glob
    internal_idx = [i for i, ty in enumerate(types) if ty == T_LI]
    return types, rel, internal_idx, paths


def text_feats(u, t, rng):
    names = rng.sample(range(NAMES), A_max_atoms(u))
    toks, star_of = [], {}

    def walk(tr, side, path, top):
        if isinstance(tr, int):
            toks.append(5 + names[tr]); return
        paren = not top
        if paren:
            toks.append(1)
        walk(tr[0], side, path + "l", False)
        if side == 0:
            star_of[path] = len(toks)
        toks.append(3)
        walk(tr[1], side, path + "r", False)
        if paren:
            toks.append(2)

    walk(u, 0, "", True); toks.append(4); walk(t, 1, "", True)
    paths = [p for p, _ in A.nodes(u)]
    return toks, [star_of[p] for p in paths], paths


def A_max_atoms(u):
    return max(A.leaves(u)) + 1


def legal_mask(u, paths):
    m = []
    for p in paths:
        s = A.get(u, p)
        m += [True, not isinstance(s[0], int), not isinstance(s[1], int)]
    return m


def opt_mask(u, dist, paths):
    pos = {p: i for i, p in enumerate(paths)}
    m = [False] * (3 * len(paths))
    for (p, k), _ in A.optimal(u, dist):
        m[3 * pos[p] + k] = True
    return m


def make_example(u, t, dist, arm, rng):
    if arm == "TXT":
        toks, ptr, paths = text_feats(u, t, rng)
        return {"toks": toks, "ptr": ptr, "legal": legal_mask(u, paths), "opt": opt_mask(u, dist, paths) if dist else None}
    types, rel, ptr, paths = graph_feats(u, t, 4, arm == "GRfull")
    return {"types": types, "rel": rel, "ptr": ptr, "legal": legal_mask(u, paths), "opt": opt_mask(u, dist, paths) if dist else None}


def gen_batch(args):
    seed, n, bs, dmax, arm = args
    rng = random.Random(seed)
    out = []
    while len(out) < bs:
        at = list(range(n)); rng.shuffle(at)
        t = A.rand_tree(rng, at)
        dist = A.bfs(t, dmax)
        by = {}
        for w, dd in dist.items():
            if dd > 0:
                by.setdefault(dd, []).append(w)
        for _ in range(32):
            d = rng.randint(1, dmax)
            if d in by:
                out.append(make_example(rng.choice(by[d]), t, dist, arm, rng))
    return out[:bs]


# ---------------- model ----------------
class RBlock(nn.Module):
    def __init__(self, d, h, ffn, rope=False):
        super().__init__()
        self.h, self.rope = h, rope
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.qkv, self.proj = nn.Linear(d, 3 * d), nn.Linear(d, d)
        self.fc1, self.fc2 = nn.Linear(d, ffn), nn.Linear(ffn, d)
        if rope:
            c, s_ = M.rope_tables(512, d // h)
            self.register_buffer("rcos", c, persistent=False)
            self.register_buffer("rsin", s_, persistent=False)

    def forward(self, z, bias):
        B, L, d = z.shape
        q, k, v = self.qkv(self.ln1(z)).view(B, L, 3, self.h, d // self.h).permute(2, 0, 3, 1, 4)
        if self.rope:
            q, k = M.apply_rope(q, self.rcos[:L], self.rsin[:L]), M.apply_rope(k, self.rcos[:L], self.rsin[:L])
        a = F.scaled_dot_product_attention(q, k, v, attn_mask=bias)
        z = z + self.proj(a.transpose(1, 2).reshape(B, L, d))
        return z + self.fc2(F.gelu(self.fc1(self.ln2(z))))


class Net(nn.Module):
    def __init__(self, arm, d=192, h=6, ffn=880, r=6, nb=4):
        super().__init__()
        self.arm, self.h, self.r = arm, h, r
        nb = 4 if arm == "GRloop" else nb
        self.nb = nb
        self.txt = arm == "TXT"
        self.emb = nn.Embedding(TXT_V if self.txt else 5, d)
        nn.init.trunc_normal_(self.emb.weight, std=0.02)
        if not self.txt:
            self.glob = nn.Parameter(torch.randn(4, d) * 0.02)
            self.relb = nn.Parameter(torch.zeros(nb, h, 12))
        self.blocks = nn.ModuleList(RBlock(d, h, ffn, rope=self.txt) for _ in range(nb))
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, 3)
        self.out_mult = 1.0                                     # muP readout multiplier (Q1 wave 2)

    def forward(self, batch, rounds=None):
        if self.txt:
            x, pad = batch["toks"], batch["pad"]
            z = self.emb(x)
            bias = torch.zeros(x.shape[0], 1, 1, x.shape[1], device=x.device).masked_fill(pad[:, None, None, :], float("-inf"))
            biases = [bias] * self.nb
        else:
            ty, rel = batch["types"], batch["rel"]
            z = self.emb(ty)
            z = torch.cat([z[:, :-4], z[:, -4:] + self.glob[None]], 1)    # last 4 nodes are the global tokens
            biases = []
            for bi in range(self.nb):
                b = self.relb[bi][:, rel].permute(1, 0, 2, 3)               # [B, h, N, N]
                biases.append(b.masked_fill((rel == R_MASK)[:, None], float("-inf")))
        if self.arm == "GRloop":
            enc, c1, c2, dec = self.blocks
            z = enc(z, biases[0])
            for _ in range(rounds or self.r):
                z = c2(c1(z, biases[1]), biases[2])
            z = dec(z, biases[3])
        else:
            for blk, b in zip(self.blocks, biases):
                z = blk(z, b)
        z = self.ln(z)
        ptr = batch["ptr"]                                                   # [B, n-1] token/node index per lhs node
        zz = torch.gather(z, 1, ptr[..., None].expand(-1, -1, z.shape[-1]))
        lg = (self.head(zz) * self.out_mult).reshape(len(ptr), -1)                             # [B, 3 (n-1)]
        return lg.masked_fill(~batch["legal"], float("-inf"))


def collate(exs, arm, dev):
    b = {"ptr": torch.tensor([e["ptr"] for e in exs], device=dev),
         "legal": torch.tensor([e["legal"] for e in exs], device=dev)}
    if exs[0]["opt"] is not None:
        b["opt"] = torch.tensor([e["opt"] for e in exs], device=dev)
    if arm == "TXT":
        L = max(len(e["toks"]) for e in exs)
        b["toks"] = torch.tensor([e["toks"] + [0] * (L - len(e["toks"])) for e in exs], device=dev)
        b["pad"] = b["toks"] == 0
    else:
        b["types"] = torch.tensor(np.array([e["types"] for e in exs]), device=dev)
        b["rel"] = torch.tensor(np.stack([e["rel"] for e in exs]), device=dev)
    return b


# ---------------- evaluation sets ----------------
def eval_set(tag, n, d, cnt, seed):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"ac_{tag}_n{n}_d{d}_{cnt}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    rng, items = random.Random(seed), []
    while len(items) < cnt:
        s = A.sample_pair(rng, n, d)
        if s is not None:
            u, t, dist = s
            items.append((u, t, frozenset(v for _, v in A.optimal(u, dist))))
    tmp = f.with_suffix(f".tmp{os.getpid()}")
    pickle.dump(items, open(tmp, "wb")); tmp.rename(f)
    return items


def grow_depth(m, old, pattern):
    """Load a trained shallower Net into m: pattern[j] = index of the old block placed at new position j, or -1 for
    a new identity block (attention-output and FFN-output projections zeroed: with pre-LN residual blocks the
    network function is unchanged exactly)."""
    sd = m.state_dict()
    for k, v in old.items():
        if k.startswith("blocks."):
            continue
        if k == "relb":
            for j, o in enumerate(pattern):
                sd["relb"][j] = v[o] if o >= 0 else 0.0
        else:
            sd[k] = v
    for j, o in enumerate(pattern):
        if o >= 0:
            for k, v in old.items():
                if k.startswith(f"blocks.{o}."):
                    sd[f"blocks.{j}." + k[len(f"blocks.{o}."):]] = v
    m.load_state_dict(sd)
    with torch.no_grad():
        for j, o in enumerate(pattern):
            if o < 0:
                for lin in (m.blocks[j].proj, m.blocks[j].fc2):
                    lin.weight.zero_(); lin.bias.zero_()


def main():
    spec = SPEC
    seed, steps, arm = spec["seed"], spec.get("steps", 6000), spec["arm"]
    nmin, nmax, dmax, bs = spec.get("nmin", 4), spec.get("nmax", 6), spec.get("dmax", 6), spec.get("bs", 256)
    dev = torch.device(spec.get("device", "cpu"))
    torch.set_num_threads(spec.get("threads", 2))
    if dev.type == "cuda":
        torch.cuda.set_per_process_memory_fraction(spec.get("vram_frac", 0.10), 0)
    torch.manual_seed(seed); rng = random.Random(seed)
    out = ROOT / "runs_prover" / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    m = Net(arm, d=spec.get("d", 192), h=spec.get("h", 6), ffn=spec.get("ffn", 880), r=spec.get("r", 6), nb=spec.get("nb", 4)).to(dev)
    if spec.get("init"):
        m.load_state_dict(torch.load(spec["init"], map_location=dev))
    if spec.get("grow_from"):                               # Q1 wave 2: function-preserving depth growth
        grow_depth(m, torch.load(Path(spec["grow_from"]) / "weights.pt", map_location=dev), spec["grow_pattern"])
    lr0 = spec.get("lr", 1e-3)
    groups = [{"params": list(m.parameters()), "mult": 1.0}]
    if spec.get("mup_base"):                                # Q1 wave 2: muP-style width scaling (Adam)
        ratio = spec.get("d", 192) / spec["mup_base"]
        hidden = [p for n, p in m.named_parameters() if n.startswith("blocks.") and p.dim() == 2]
        hid = {id(p) for p in hidden}
        groups = [{"params": hidden, "mult": 1.0 / ratio},
                  {"params": [p for p in m.parameters() if id(p) not in hid], "mult": 1.0}]
        nn.init.zeros_(m.head.weight); nn.init.zeros_(m.head.bias)
        m.out_mult = 1.0 / ratio
    opt = torch.optim.AdamW(groups, lr=lr0, betas=(0.9, 0.95), weight_decay=0.01)
    n_params = sum(p.numel() for p in m.parameters())
    erng = random.Random(seed + 99)
    PROOFS = []

    @torch.no_grad()
    def logits(us, ts):
        exs = [make_example(u, t, None, arm, erng) for u, t in zip(us, ts)]
        return torch.log_softmax(m(collate(exs, arm, dev)), -1).cpu(), [[p for p, _ in A.nodes(u)] for u in us]

    def act_of(u, paths, a):
        return (paths[a // 3], a % 3)

    @torch.no_grad()
    def evaluate(items, d, lean_check=None):
        cnt = len(items)
        us = [u for u, _, _ in items]; ts = [t for _, t, _ in items]
        lp, pp = logits(us, ts)
        act = sum(A.put(u, act_of(u, pths, int(row.argmax()))[0],
                        A.rewrite(A.get(u, act_of(u, pths, int(row.argmax()))[0]), act_of(u, pths, int(row.argmax()))[1])) in optn
                  for (u, t, optn), row, pths in zip(items, lp, pp))
        cur, done, trace = list(us), [None] * cnt, [[] for _ in range(cnt)]
        for s in range(2 * d + 4):
            live = [i for i in range(cnt) if done[i] is None]
            if not live:
                break
            lp, pp = logits([cur[i] for i in live], [ts[i] for i in live])
            for i, row, pths in zip(live, lp, pp):
                a = act_of(cur[i], pths, int(row.argmax()))
                trace[i].append(A.tactic(cur[i], a))
                cur[i] = A.put(cur[i], a[0], A.rewrite(A.get(cur[i], a[0]), a[1]))
                if cur[i] == ts[i]:
                    done[i] = s + 1
        res = {"act": act / cnt, "opt": float(np.mean([x == d for x in done])),
               "solve": float(np.mean([x is not None for x in done]))}
        beams = [[(0.0, u)] for u in us]; found = [False] * cnt     # beam 4 over legal moves
        for _ in range(d):
            flat = [(i, s0, w) for i in range(cnt) if not found[i] for s0, w in beams[i]]
            if not flat:
                break
            lp, pp = logits([w for _, _, w in flat], [ts[i] for i, _, _ in flat])
            cand = {}
            for (i, s0, w), row, pths in zip(flat, lp, pp):
                for a in range(len(row)):
                    if row[a] > -1e30:
                        pa = act_of(w, pths, a)
                        cand.setdefault(i, []).append((s0 + float(row[a]), A.put(w, pa[0], A.rewrite(A.get(w, pa[0]), pa[1]))))
            for i, cs in cand.items():
                cs.sort(key=lambda c: -c[0]); seen, nb = set(), []
                for c in cs:
                    if c[1] not in seen:
                        seen.add(c[1]); nb.append(c)
                    if len(nb) == 4:
                        break
                beams[i] = nb; found[i] = any(v == ts[i] for _, v in nb)
        res["beam4_opt"] = float(np.mean(found))
        if lean_check is not None:                                  # replay claimed greedy proofs in Lean
            ok = tried = 0
            for (u, t, _), dn, tr in zip(items, done, trace):
                if dn is None or tried >= lean_check:
                    continue
                tried += 1
                ps, _ = R.start_goal(A.statement(u, t, len(A.leaves(u))))
                res_ = None
                for tac in tr:
                    res_ = R.tactic(ps, tac)
                    if "error" in res_:
                        break
                    ps = res_["proofState"]
                good = res_ is not None and res_.get("proofStatus") == "Completed"
                ok += good
                PROOFS.append({"n": len(A.leaves(u)), "d": d, "statement": A.statement(u, t, len(A.leaves(u))),
                               "tactics": tr, "repl_ok": bool(good)})
            res["lean_ok"] = ok / tried if tried else None
            res["lean_tried"] = tried
        return res

    def run_eval(tag, seed_fn, cnt, lean_check=None):
        res = {}
        for n, d in spec.get("eval", EVAL):
            items = eval_set(tag, n, d, cnt, seed_fn(n, d))
            t1 = time.time()
            for k_, v_ in evaluate(items, d, lean_check).items():
                res[f"{tag}_n{n}d{d}_{k_}"] = round(v_, 4) if isinstance(v_, float) else v_
            res[f"{tag}_n{n}d{d}_ms_per_item"] = round(1000 * (time.time() - t1) / cnt, 2)
        return res

    # ---------------- stage 2: verified expert iteration with a curriculum (inactive unless spec "ei") ----------
    ei = spec.get("ei")
    LEVELS = [(n_, k_) for n_ in range(4, 11) for k_ in (2, 4, 6, 8, 10, 12, 14, 16) if k_ <= 2 * n_]
    eist = {"level": spec.get("level0", 0), "refreshes": 0, "tried": 0, "proved": 0, "lean_rejects": 0, "added": 0,
            "level_hist": []}
    buf, demo = {}, {}
    if spec.get("demo_k") is not None:                     # k demonstration goals with full optimal traces
        drng = random.Random(seed * 1000 + 7919)
        for _ in range(spec["demo_k"]):
            n_ = drng.randint(nmin, nmax)
            u, t, dist = A.sample_pair(drng, n_, drng.randint(1, dmax))
            w = u
            while w != t:
                demo.setdefault(n_, []).append(make_example(w, t, dist, arm, drng))
                w = A.optimal(w, dist)[0][1]
    if ei:
        from lvr.lean_repl import Repl
        REI = Repl()
        orng = random.Random(seed * 1000 + 31)

        def scramble(t, k):
            u = t
            for _ in range(k):
                u = orng.choice(A.moves(u))[1]
            return u

        @torch.no_grad()
        def rollout(us, ts, n_, temp, max_steps):
            cur, tr, res = list(us), [[] for _ in us], [None] * len(us)
            live = [i for i in range(len(us)) if us[i] != ts[i]]
            for _ in range(max_steps):
                if not live:
                    break
                lp, pp = logits([cur[i] for i in live], [ts[i] for i in live])
                if temp > 0:
                    a_ = torch.multinomial(torch.softmax(lp / temp, -1), 1)[:, 0].tolist()
                else:
                    a_ = lp.argmax(-1).tolist()
                nl = []
                for i, a, pths in zip(live, a_, pp):
                    act = act_of(cur[i], pths, a)
                    tr[i].append((cur[i], a)); cur[i] = A.put(cur[i], act[0], A.rewrite(A.get(cur[i], act[0]), act[1]))
                    if cur[i] == ts[i]:
                        res[i] = tr[i]
                    else:
                        nl.append(i)
                live = nl
            return res

        def ei_refresh():
            m.eval(); eist["refreshes"] += 1
            li = eist["level"]
            goals = []
            for _ in range(ei.get("goals", 256)):
                cur_level = orng.random() < 0.7 or li == 0
                n_, k_ = LEVELS[li] if cur_level else LEVELS[orng.randint(0, li - 1)]
                at = list(range(n_)); orng.shuffle(at)
                t = A.rand_tree(orng, at)
                u = scramble(t, k_)
                if u != t:
                    goals.append((n_, k_, u, t, cur_level))
            by_n = {}
            for g in goals:
                by_n.setdefault(g[0], []).append(g)
            cur_ok = cur_n = 0
            for n_, gs in by_n.items():
                us = [g[2] for g in gs]; ts = [g[3] for g in gs]
                best = [None] * len(gs)
                for r_ in range(ei.get("samples", 4)):
                    for i, tr in enumerate(rollout(us, ts, n_, 0 if r_ == 0 else ei.get("temp", 1.0),
                                                   2 * max(g[1] for g in gs) + 4)):
                        if tr is not None and (best[i] is None or len(tr) < len(best[i])):
                            best[i] = tr
                for g, tr in zip(gs, best):
                    eist["tried"] += 1
                    if g[4]:
                        cur_n += 1
                    if tr is None:
                        continue
                    # verify in Lean before the proof may enter the buffer
                    ps, _ = REI.start_goal(A.statement(g[2], g[3], n_))
                    rr = None
                    for w, a in tr:
                        pths = [p_ for p_, _ in A.nodes(w)]
                        rr = REI.tactic(ps, A.tactic(w, act_of(w, pths, a)))
                        if "error" in rr:
                            break
                        ps = rr["proofState"]
                    if rr is None or rr.get("proofStatus") != "Completed":
                        eist["lean_rejects"] += 1
                        continue
                    eist["proved"] += 1
                    cur_ok += g[4]
                    for w, a in tr:
                        buf.setdefault(n_, collections.deque(maxlen=ei.get("buf", 40000))).append((w, g[3], a))
                        eist["added"] += 1
            rate = cur_ok / max(cur_n, 1)
            eist["level_hist"].append((li, round(rate, 3)))
            if cur_n >= 32 and rate >= ei.get("promote", 0.8) and li < len(LEVELS) - 1:
                eist["level"] = li + 1
            m.train()

        def buf_batch():
            ns = [n_ for n_, q in buf.items() if len(q) >= 64]
            if not ns:
                return None
            n_ = orng.choices(ns, weights=[len(buf[x]) for x in ns])[0]
            exs = []
            for _ in range(bs):
                w, t, a = orng.choice(buf[n_])
                e = make_example(w, t, None, arm, orng)
                mk = [False] * len(e["legal"]); mk[a] = True; e["opt"] = mk
                exs.append(e)
            return exs

    def demo_batch():
        n_ = rng.choices(list(demo), weights=[len(v) for v in demo.values()])[0]
        return [rng.choice(demo[n_]) for _ in range(bs)]

    pool = mp.Pool(spec.get("workers", 4))
    pending = [pool.apply_async(gen_batch, ((seed * 100003 + i, rng.randint(nmin, nmax), bs, dmax, arm),))
               for i in range(1, 9)]
    nxt_i = 9
    log = open(out / "log.jsonl", "w"); t0 = time.time(); t_wait = 0.0; rec = {"step": 0}
    skipped = 0; exs = None
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr0 * g.get("mult", 1.0) * (0.1 + 0.9 * 0.5 * (1 + np.cos(np.pi * st / steps))) * min(1.0, st / max(1, spec.get("warmup", 0)))
        exs = None
        if ei and st % ei.get("every", 50) == 1:
            ei_refresh()
        if ei and rng.random() < ei.get("frac", 0.5):
            exs = buf_batch()
        if exs is None and spec.get("demo_k") is not None:
            exs = demo_batch() if demo else (buf_batch() if ei else None)
        if exs is None and spec.get("demo_k") is None:
            tw = time.time(); exs = pending.pop(0).get(); t_wait += time.time() - tw
            pending.append(pool.apply_async(gen_batch, ((seed * 100003 + nxt_i, rng.randint(nmin, nmax), bs, dmax, arm),)))
            nxt_i += 1
        if exs is None:                            # zero label budget and no verified proofs yet
            skipped += 1
        else:
            b = collate(exs, arm, dev)
            lp = torch.log_softmax(m(b), -1)
            loss = -torch.logsumexp(lp.masked_fill(~b["opt"], float("-inf")), -1).mean()
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % spec.get("eval_every", 1000) == 0 or st == steps:
            m.eval()
            rec = {"step": st, "loss": round(float(loss.detach()), 4) if exs is not None else None, "s": round(time.time() - t0), "wait_s": round(t_wait), "skipped": skipped}
            if ei:
                rec.update({f"ei_{k_}": v_ for k_, v_ in eist.items() if k_ != "level_hist"})
                rec["ei_level_nk"] = LEVELS[eist["level"]]; rec["ei_buf"] = sum(len(q) for q in buf.values())
                rec["ei_last_rate"] = eist["level_hist"][-1][1] if eist["level_hist"] else None
            rec.update(run_eval("dev", lambda n, d: 4242 + 100 * n + d, 128))
            m.train()
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    pool.terminate()
    if ei:
        REI.close()
    train_s = round(time.time() - t0)
    torch.save(m.state_dict(), out / "weights.pt")
    m.eval()
    global R
    from lvr.lean_repl import Repl
    R = Repl()
    tag, sf = ("pilot", lambda n, d: 777 + 100 * n + d) if spec.get("pilot") else ("test", lambda n, d: TEST_SEED * 1000 + 100 * n + d)
    test = run_eval(tag, sf, spec.get("n_test", 500), lean_check=spec.get("lean_check", 100))
    R.close()
    with open(out / "proofs.jsonl", "w") as f:                # claimed greedy proofs, for independent re-verification
        for pr in PROOFS:
            f.write(json.dumps(pr) + "\n")
    (out / "result.json").write_text(json.dumps({"spec": spec, "final_dev": rec, "test": test, "n_params": n_params,
                                                 "train_s": train_s, "device": str(dev),
                                                 "ei": eist if ei else None,
                                                 "demo_pairs": sum(len(v) for v in demo.values()) if demo else None},
                                                indent=1))
    print(json.dumps(test), flush=True)


R = None
if __name__ == "__main__":
    main()
