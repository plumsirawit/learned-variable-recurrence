#!/usr/bin/env python3
"""F4 V64 (followons/F4_v64_value_pilot_spec.md §3, §5, addendum 1 item 4).

Model: the parent TacGen (unchanged policy head) + one input row for the query token <V> (id nv) + `vhead`, 64 output
rows over value bins read ONLY at the <V> position (restricted softmax). Value sequence: [goal chars (last GOAL_MAX)]
<V>. V(s) = sum_b softmax(vhead(h))_b * (b + 0.5) / 64. At initialisation the policy equals the parent exactly.

  f4_v64.py train SPEC   SPEC = {"name", "parent", "seed", "steps": 3000, "bs": 64, "value_frac": 0.25 (0 = control C),
                                 "lr": 1e-4, "warmup": 100, "eval_every": 1000}
  f4_v64.py gate RUN [RUN ...]   cal/OOD AUC + theorem bootstrap; Brier; gate G-V (spec §4) per run; aggregates only
Runs live in /tmp/lvr-spongn/learnpilots/f4/runs/<name>. Labels: /home/c/spongn/lvr_share/f4/labels_<split>.jsonl.gz.
Policy data: the parent's view (/tmp/lvr-spongn/learnpilots/train_<view>.jsonl.gz); dev NLL on dev_all (as lp_train)."""
import gzip
import json
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv; sys.argv = [sys.argv[0]]
import train_tacgen as TG  # noqa: E402
sys.argv = _argv
torch, nn, F = TG.torch, TG.nn, TG.F
import os  # noqa: E402
LP = Path("/tmp/lvr-spongn/learnpilots"); RUNS = Path(os.environ.get("F4_RUNS", str(LP / "f4" / "runs")))
LAB = Path(os.environ.get("F4_LAB", "/home/c/spongn/lvr_share/f4"))
NB = 64
CENT = None


def load_parent_spec(run):
    return json.loads((Path(run) / "result.json").read_text())["spec"]


def build(model_spec, vocab, dev):
    """TacGen from the (parent) model spec, extended with the <V> input row and vhead."""
    nv = len(vocab) + 4
    TG.GOAL_MAX = model_spec.get("goal_max", TG.GOAL_MAX)
    m = TG.model_from_spec(model_spec, nv, vocab)
    d = m.emb.weight.shape[1]
    emb = nn.Embedding(nv + 1, d); nn.init.normal_(emb.weight, std=0.02)
    m.emb = emb
    m.vhead = nn.Linear(d, NB, bias=False); nn.init.normal_(m.vhead.weight, std=0.02)
    m.vq = nv
    return m.to(dev)


def load_parent_into(m, parent, dev):
    sd = torch.load(Path(parent) / "weights.pt", map_location=dev)
    with torch.no_grad():
        m.emb.weight[:sd["emb.weight"].shape[0]].copy_(sd["emb.weight"])
    rest = {k: v for k, v in sd.items() if k != "emb.weight"}
    missing, unexpected = m.load_state_dict(rest, strict=False)
    assert set(missing) == {"emb.weight", "vhead.weight"} and not unexpected, (missing, unexpected)


def enc_value(goal, vocab, vq):
    return [vocab.get(ch, TG.UNK) for ch in goal[-TG.GOAL_MAX:]] + [vq]


def value_logits(m, seqs, dev):
    T = max(len(s) for s in seqs)
    ids = torch.full((len(seqs), T), TG.PAD, dtype=torch.long)
    for i, s in enumerate(seqs):
        ids[i, :len(s)] = torch.tensor(s)
    ids = ids.to(dev)
    _, h = m(ids, hidden=True)
    last = torch.tensor([len(s) - 1 for s in seqs], device=dev)
    return m.vhead(h[torch.arange(len(seqs), device=dev), last].float()).float()


def two_hot(v, dev):
    x = torch.tensor(v, dtype=torch.float32, device=dev) * NB - 0.5
    x = x.clamp(0, NB - 1)
    lo = x.floor().long(); hi = (lo + 1).clamp(max=NB - 1); w = x - lo.float()
    t = torch.zeros(len(v), NB, device=dev)
    t.scatter_add_(1, lo[:, None], (1 - w)[:, None]); t.scatter_add_(1, hi[:, None], w[:, None])
    return t


@torch.no_grad()
def values(m, goals, vocab, dev, bs=32):
    cent = (torch.arange(NB, device=dev, dtype=torch.float32) + 0.5) / NB
    out = []
    for i in range(0, len(goals), bs):
        seqs = [enc_value(g, vocab, m.vq) for g in goals[i:i + bs]]
        with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
            lg = value_logits(m, seqs, dev)
        out += (torch.softmax(lg, -1) @ cent).tolist()
    return out


def read_labels(split):
    p = LAB / f"labels_{split}.jsonl.gz"
    return [json.loads(l) for l in gzip.open(p, "rt")] if p.exists() else []


def auc(scores, labels):
    """Mann-Whitney AUC with tie handling."""
    pairs = sorted(zip(scores, labels))
    n1 = sum(labels); n0 = len(labels) - n1
    if not n1 or not n0:
        return None
    r, i, rs = 0, 0, 0.0
    while i < len(pairs):
        j = i
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            j += 1
        avg = (i + 1 + j) / 2.0
        rs += avg * sum(l for _, l in pairs[i:j]); i = j
    return (rs - n1 * (n1 + 1) / 2) / (n1 * n0)


def train(sp):
    random.seed(sp["seed"]); torch.manual_seed(sp["seed"])
    dev = torch.device(sp.get("device", "cuda"))
    psp = load_parent_spec(sp["parent"]); vocab = json.loads((Path(sp["parent"]) / "vocab.json").read_text())
    m = build(psp, vocab, dev); load_parent_into(m, sp["parent"], dev); m.train()
    out = RUNS / sp["name"]; out.mkdir(parents=True, exist_ok=True)
    pol = [(json.loads(l)["goal"], json.loads(l)["tactic"]) for l in gzip.open(LP / f"train_{psp['view']}.jsonl.gz", "rt")]
    vtr = read_labels("train") if sp.get("value_frac", 0.25) > 0 else []
    vval = read_labels("val")
    dv = [(json.loads(l)["goal"], json.loads(l)["tactic"]) for l in gzip.open(LP / "dev_all.jsonl.gz", "rt")]
    dsub = random.Random(7).sample(dv, min(2000, len(dv)))
    dev_b = [TG.encode(g, t, vocab) for g, t in dsub]; dev_chars = sum(len(t) + 1 for _, t in dsub)
    rrng = random.Random(sp["seed"] + 1000); vrng = random.Random(sp["seed"] + 3000)
    steps, bs, lr0, wu = sp.get("steps", 3000), sp.get("bs", 64), sp.get("lr", 1e-4), sp.get("warmup", 100)
    nval = int(round(bs * sp.get("value_frac", 0.25))) if vtr else 0
    opt = torch.optim.AdamW(m.parameters(), lr=lr0, betas=(0.9, 0.95), weight_decay=0.01)
    mb = sp.get("mb", 16); log = open(out / "log.jsonl", "w"); t0 = time.time(); rec = {}
    ac = dict(device_type=dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda")
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr0 * min(1.0, st / wu)
        pex = [TG.encode(*random.choice(pol), vocab) for _ in range(bs - nval)]
        vex = [vrng.choice(vtr) for _ in range(nval)]
        if m.loop and psp["loop"].get("rand", True):
            m.set_r(rrng)
        opt.zero_grad()
        ntok = sum(len(s) - p for s, p in pex); lp = lv = 0.0
        for i in range(0, len(pex), mb):
            ids, tgt = TG.batchify(pex[i:i + mb], dev)
            with torch.autocast(**ac):
                l = F.cross_entropy(m(ids).float().view(-1, len(vocab) + 4), tgt.view(-1), ignore_index=-100,
                                    reduction="sum") / ntok
            l.backward(); lp += float(l)
        for i in range(0, len(vex), mb):
            ch = vex[i:i + mb]
            with torch.autocast(**ac):
                lg = value_logits(m, [enc_value(r["goal"], vocab, m.vq) for r in ch], dev)
            l = -(two_hot([r["v"] for r in ch], dev) * torch.log_softmax(lg, -1)).sum() / max(1, nval)
            l.backward(); lv += float(l)
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % sp.get("eval_every", 1000) == 0 or st == steps:
            m.eval()
            with torch.no_grad():
                tot = 0.0
                for i in range(0, len(dev_b), 32):
                    ids, tgt = TG.batchify(dev_b[i:i + 32], dev)
                    with torch.autocast(**ac):
                        tot += float(F.cross_entropy(m(ids).float().view(-1, len(vocab) + 4), tgt.view(-1),
                                                     ignore_index=-100, reduction="sum"))
            va = None
            if vval and nval:
                vs = vval if len(vval) <= 4000 else random.Random(5).sample(vval, 4000)
                va = auc(values(m, [r["goal"] for r in vs], vocab, dev), [r["pos"] for r in vs])
            m.train()
            rec = {"step": st, "loss_pol": round(lp, 4), "loss_val": round(lv, 4), "dev_nll_char": round(tot / dev_chars, 4),
                   "val_auc": va, "s": round(time.time() - t0)}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "vocab.json").write_text(json.dumps(vocab))
    ms = {k: v for k, v in psp.items() if k in ("d", "L", "h", "ffn", "loop", "goal_max", "pd", "track", "compile")}
    (out / "result.json").write_text(json.dumps({"spec": dict(ms, v64=True, f4=sp, parent=sp["parent"]), "final": rec,
                                                 "n_value_train": len(vtr), "train_s": round(time.time() - t0)}, indent=1))


def load_run(run, dev):
    rs = json.loads((Path(run) / "result.json").read_text())["spec"]; vocab = json.loads((Path(run) / "vocab.json").read_text())
    m = build(rs, vocab, dev); m.load_state_dict(torch.load(Path(run) / "weights.pt", map_location=dev)); m.eval()
    if m.loop:
        m.r_eval = 3
    return m, vocab


def gate(runs, dev=torch.device("cuda"), nboot=2000):
    cal, ood = read_labels("cal"), read_labels("ood")
    res = {"n_cal": len(cal), "cal_pos": sum(r["pos"] for r in cal), "n_ood": len(ood), "ood_pos": sum(r["pos"] for r in ood)}
    for run in runs:
        m, vocab = load_run(run, dev)
        out = {}
        for name, rows in (("cal", cal), ("ood", ood)):
            if not rows:
                continue
            v = values(m, [r["goal"] for r in rows], vocab, dev); y = [r["pos"] for r in rows]
            a = auc(v, y)
            keys = sorted({tuple(r["key"]) for r in rows}); idx = {}
            for i, r in enumerate(rows):
                idx.setdefault(tuple(r["key"]), []).append(i)
            rng = random.Random(11); bs = []
            for _ in range(nboot):
                sel = [i for k in rng.choices(keys, k=len(keys)) for i in idx[k]]
                b = auc([v[i] for i in sel], [y[i] for i in sel])
                if b is not None:
                    bs.append(b)
            bs.sort()
            tgt = [r["v"] for r in rows]
            out[name] = {"auc": a, "ci95": [bs[int(0.025 * len(bs))], bs[int(0.975 * len(bs)) - 1]] if bs else None,
                         "brier_vs_target": sum((p - t) ** 2 for p, t in zip(v, tgt)) / len(v),
                         "mean_v_pos": sum(p for p, t in zip(v, y) if t) / max(1, sum(y)),
                         "mean_v_neg": sum(p for p, t in zip(v, y) if not t) / max(1, len(y) - sum(y))}
        c = out.get("cal", {})
        out["gate_pass"] = bool(res["cal_pos"] >= 200 and c.get("auc") is not None and c["auc"] >= 0.70
                                and c["ci95"] and c["ci95"][0] > 0.60
                                and (res["ood_pos"] < 30 or (out.get("ood", {}).get("auc") or 0) > 0.60))
        res[Path(run).name] = out
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    if sys.argv[1] == "train":
        train(json.loads(sys.argv[2]))
    elif sys.argv[1] == "gate":
        gate(sys.argv[2:])
