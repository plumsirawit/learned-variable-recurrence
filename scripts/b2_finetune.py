#!/usr/bin/env python3
"""Science v2 B2 Phase I fine-tuner (22 Dec 2026). Starts every arm from the same C0 D4 checkpoint and gives it the same
number of optimizer steps and batch size. Arms differ only in what fills the batch and in the loss:

  human      : (goal, tactic) human pairs, sequence-mean NLL (every LM example is normalised by its own tactic length,
               so longer actions get no extra gradient weight; the same in every arm)
  extra      : additional (goal, tactic) pairs (EI proofs, exposure control), same loss as human
  pos        : groups {goal, positives[]} of verified positives for one state;
               mode "samp": one positive drawn uniformly per visit, ordinary NLL       (B-samp)
               mode "set" : -log sum_{t in P} p(t | s), set-valued likelihood          (B-set)
  app        : auxiliary applicability head: {goal, tactic, applies}, BCE on the hidden state at the tactic's EOS
  val        : auxiliary value head: {goal, d_traj, d_min}, cross-entropy over distance bins on the hidden state at SEP

Spec (JSON argv[1]): name, init (run dir), seed, steps, bs, lr, warmup, frac {extra, pos} (fractions of the LM batch),
files {extra, pos, app, val}, pos_mode, aux {app: lambda, val: lambda, val_target: traj|min}, bs_aux, max_pos.
Saves weights.pt (TacGen only, loadable by m4_search) + heads.pt + result.json (arch fields copied from init).
"""
import gzip, json, math, random, sys, time
from pathlib import Path
import torch
import torch.nn as nn
import torch.nn.functional as F

SP = json.loads(sys.argv[1]); sys.argv = sys.argv[:1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_tacgen as TG

ROOT = Path("/tmp/lvr-spongn/runs_b2/ft")
VBINS = [0, 1, 2, 3, 4, 6, 8, 12, 10**9]          # distance bins: 0 (closed), 1, 2, 3, 4-5, 6-7, 8-11, >=12/unknown


def vbin(d):
    for i in range(len(VBINS) - 1):
        if VBINS[i] <= d < VBINS[i + 1]:
            return i
    return len(VBINS) - 2


def rd(path):
    op = gzip.open if str(path).endswith(".gz") else open
    return [json.loads(l) for l in op(path, "rt")]


def seq_nll(m, exs, dev, V):
    """Per-example summed tactic NLL and tactic length (tokens incl. EOS).
    24 Dec (B2 Phase II, 42M): models above 20M parameters run in 4 contiguous chunks with activation recomputation
    (torch.utils.checkpoint). Per-example values do not depend on the chunking (causal model, right padding), so the
    loss and gradient equal the full-batch ones; only peak memory changes. Smaller models take the original path."""
    nmb = 4 if torch.is_grad_enabled() and sum(p.numel() for p in m.parameters()) > 20_000_000 and len(exs) > 4 else 1
    if nmb > 1:
        import torch.utils.checkpoint as CK
        k = -(-len(exs) // nmb); ss, nn_ = [], []
        for i in range(0, len(exs), k):
            ids, tgt = TG.batchify(exs[i:i + k], dev)
            def f(ids, tgt=tgt):
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    lg = m(ids).float()
                l = F.cross_entropy(lg.view(-1, V), tgt.view(-1), ignore_index=-100, reduction="none").view(tgt.shape)
                return (l * (tgt != -100).float()).sum(1)
            ss.append(CK.checkpoint(f, ids, use_reentrant=False)); nn_.append((tgt != -100).float().sum(1))
        return torch.cat(ss), torch.cat(nn_)
    ids, tgt = TG.batchify(exs, dev)
    with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
        lg = m(ids).float()
    l = F.cross_entropy(lg.view(-1, V), tgt.view(-1), ignore_index=-100, reduction="none").view(tgt.shape)
    on = (tgt != -100).float()
    return (l * on).sum(1), on.sum(1)


def main():
    random.seed(SP["seed"]); torch.manual_seed(SP["seed"])
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    init = Path(SP["init"]); isp = json.loads((init / "result.json").read_text())["spec"]
    TG.GOAL_MAX = isp.get("goal_max", TG.GOAL_MAX)
    vocab = json.loads((init / "vocab.json").read_text()); V = len(vocab) + 4
    m = TG.model_from_spec(isp, V, vocab).to(dev)
    m.load_state_dict(torch.load(init / "weights.pt", map_location=dev))
    d = m.emb.weight.shape[1]
    aux = SP.get("aux", {})
    heads = nn.ModuleDict()
    if aux.get("app"):
        heads["app"] = nn.Linear(d, 1)
    if aux.get("val"):
        heads["val"] = nn.Linear(d, len(VBINS) - 1)
    heads.to(dev)
    tr = TG.load("train", "auto"); dv = TG.load("dev", "auto")
    fl = SP.get("files", {})
    extra = [(r["goal"], r["tactic"]) for r in rd(fl["extra"])] if fl.get("extra") else []
    pos = [r for r in rd(fl["pos"])] if fl.get("pos") else []
    app = rd(fl["app"]) if fl.get("app") else []
    val = rd(fl["val"]) if fl.get("val") else []
    ok = lambda t: t and len(t) <= TG.TAC_MAX
    extra = [(g, t) for g, t in extra if ok(t)]
    for r in pos:
        r["positives"] = [t for t in dict.fromkeys(r["positives"]) if ok(t)][:SP.get("max_pos", 8)]
    pos = [r for r in pos if r["positives"]]
    app = [r for r in app if ok(r["tactic"])]
    fr = SP.get("frac", {}); fe, fp = fr.get("extra", 0.0), fr.get("pos", 0.0)
    params = list(m.parameters()) + list(heads.parameters())
    lr0, steps, bs, wu = SP["lr"], SP["steps"], SP.get("bs", 64), SP.get("warmup", 200)
    opt = torch.optim.AdamW(params, lr=lr0, betas=(0.9, 0.95), weight_decay=0.01)
    drng = random.Random(7); dsub = drng.sample(dv, 2000); dev_b = [TG.encode(g, t, vocab) for g, t in dsub]
    dev_chars = sum(len(t) + 1 for _, t in dsub)
    out = ROOT / SP["name"]; out.mkdir(parents=True, exist_ok=True)
    (out / "vocab.json").write_text(json.dumps(vocab))
    log = open(out / "log.jsonl", "w"); t0 = time.time()
    expo = {"human": 0, "extra": 0, "pos_groups": 0, "pos_seqs": 0, "app": 0, "val": 0}
    print(f"init {init.name} train {len(tr)} extra {len(extra)} pos {len(pos)} app {len(app)} val {len(val)}", flush=True)
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr0 * min(1.0, st / wu) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * st / steps)))
        plain, groups = [], []
        for _ in range(bs):
            u = random.random()
            if pos and u < fp:
                groups.append(random.choice(pos))
            elif extra and u < fp + fe:
                plain.append(random.choice(extra)); expo["extra"] += 1
            else:
                plain.append(random.choice(tr)); expo["human"] += 1
        terms = []
        if plain:
            s, n = seq_nll(m, [TG.encode(g, t, vocab) for g, t in plain], dev, V)
            terms.append(s / n)
        if groups:
            expo["pos_groups"] += len(groups)
            if SP.get("pos_mode", "samp") == "samp":
                s, n = seq_nll(m, [TG.encode(r["goal"], random.choice(r["positives"]), vocab) for r in groups], dev, V)
                terms.append(s / n); expo["pos_seqs"] += len(groups)
            else:
                flat = [(i, t) for i, r in enumerate(groups) for t in r["positives"]]
                s, n = seq_nll(m, [TG.encode(groups[i]["goal"], t, vocab) for i, t in flat], dev, V)
                gi = torch.tensor([i for i, _ in flat], device=dev); G = len(groups)
                lse = torch.full((G,), -float("inf"), device=dev).scatter_reduce(0, gi, -s, "amax")
                ssum = torch.zeros(G, device=dev).index_add(0, gi, torch.exp(-s - lse[gi]))
                logp_set = lse + torch.log(ssum)                       # log sum_t p(t | s)
                nbar = torch.zeros(G, device=dev).index_add(0, gi, n) / torch.bincount(gi, minlength=G)
                terms.append(-logp_set / nbar); expo["pos_seqs"] += len(flat)
        loss = torch.cat(terms).mean()
        logs = {}
        if "app" in heads and app:
            b = random.sample(app, min(SP.get("bs_aux", 64), len(app)))
            exs = [TG.encode(r["goal"], r["tactic"], vocab) for r in b]
            ids, tgt = TG.batchify(exs, dev)
            with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                _, h = m(ids, hidden=True)
            last = torch.tensor([len(s) - 1 for s, _ in exs], device=dev)
            z = heads["app"](h[torch.arange(len(exs), device=dev), last].float())[:, 0]
            la = F.binary_cross_entropy_with_logits(z, torch.tensor([float(r["applies"]) for r in b], device=dev))
            loss = loss + aux["app"] * la; logs["app_bce"] = float(la); expo["app"] += len(b)
        if "val" in heads and val:
            b = random.sample(val, min(SP.get("bs_aux", 64), len(val)))
            exs = [TG.encode(r["goal"], "", vocab) for r in b]
            ids, _ = TG.batchify(exs, dev)
            with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                _, h = m(ids, hidden=True)
            at = torch.tensor([p - 1 for _, p in exs], device=dev)
            zl = heads["val"](h[torch.arange(len(exs), device=dev), at].float())
            key = "d_min" if aux.get("val_target") == "min" else "d_traj"
            lv = F.cross_entropy(zl, torch.tensor([vbin(r[key]) for r in b], device=dev))
            loss = loss + aux["val"] * lv; logs["val_ce"] = float(lv); expo["val"] += len(b)
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step()
        if st % SP.get("eval_every", 1000) == 0 or st == steps:
            m.eval(); tot = 0.0
            with torch.no_grad(), torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                for i in range(0, len(dev_b), 64):
                    ids, tgt = TG.batchify(dev_b[i:i + 64], dev)
                    tot += float(F.cross_entropy(m(ids).float().view(-1, V), tgt.view(-1), ignore_index=-100, reduction="sum"))
            m.train()
            rec = {"step": st, "loss": round(float(loss), 4), "dev_nll_char": round(tot / dev_chars, 4), **logs,
                   "s": round(time.time() - t0)}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    torch.save(heads.state_dict(), out / "heads.pt")
    spec = dict(isp); spec.update({"b2": SP, "name": SP["name"]})
    (out / "result.json").write_text(json.dumps({"spec": spec, "final": rec, "exposure": expo,
                                                 "n": {"extra": len(extra), "pos": len(pos), "app": len(app), "val": len(val)},
                                                 "train_s": round(time.time() - t0)}, indent=1))


if __name__ == "__main__":
    main()
