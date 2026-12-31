#!/usr/bin/env python3
"""Follow-on trainer (reports/science_v2/followons/F1-F3 specs). Usage: fo_train.py SPEC_JSON

Imports the UNMODIFIED train_tacgen (+ pd_tacgen families) and runs a copy of train_tacgen.main with opt-in keys.
With every key below at its default the run is bit-identical to `pd_tacgen.py train SPEC` (checked by
fo_tests.py on CPU). Keys:
  goal_loss: "none" (default) | "all" (mean CE over goal+SEP+tactic+EOS positions) |
             "sum" (tactic-mean CE + goal-mean CE; tactic term identical to "none")       [F1]
  augment:   {"p": 0.5, "rename": true, "shuffle": true} or absent                         [F2] (fo_augment.py)
  optim:     "adamw" (default) | "muon" (Muon on 2-D block weights, AdamW on the rest)    [F3]
  muon_lr (0.02), muon_momentum (0.95)
  sched:     "cosine" (default) | "warmdown" (flat after warm-up, linear to 0.1x over the last warmdown_frac=0.65)
  precision: "bf16" (default autocast) | "fp16" (autocast fp16 + GradScaler; skipped steps logged)
Dev NLL is ALWAYS tactic-only (the train_tacgen dev subsample), whatever goal_loss is.
Extra log fields: sup_tac, sup_goal (supervised positions in the last step's batch), skipped (fp16 cumulative)."""
import json
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
SPEC = json.loads(sys.argv[1])
sys.argv = [sys.argv[0], sys.argv[1]]
import pd_tacgen  # noqa: E402,F401  (installs the pd families on train_tacgen)
import train_tacgen as TG  # noqa: E402
import fo_augment  # noqa: E402
import os  # noqa: E402

torch, F = TG.torch, TG.F
if os.environ.get("LVR_DS"):                       # hosts other than swart (Zahedi): data and run roots by env
    TG.DS = Path(os.environ["LVR_DS"])
if os.environ.get("LVR_RUNS"):
    TG.ROOT = Path(os.environ["LVR_RUNS"])


def batchify_fo(exs, dev, mode):
    """Like TG.batchify, plus goal-position targets. Returns ids, tgt_tac, tgt_goal (tgt_goal None for 'none')."""
    ids, tgt = TG.batchify(exs, dev)
    if mode == "none":
        return ids, tgt, None
    T = ids.shape[1]
    tg = torch.full((len(exs), T), -100, dtype=torch.long)
    for i, (s, p) in enumerate(exs):
        if p > 1:                                   # positions 0..p-2 predict s[1..p-1] (goal chars and SEP)
            tg[i, :p - 1] = torch.tensor(s[1:p])
    return ids, tgt, tg.to(dev)


class Muon(torch.optim.Optimizer):
    """Muon (momentum + Nesterov, 5 Newton-Schulz steps in fp32), decoupled weight decay as AdamW's."""

    def __init__(self, params, lr=0.02, momentum=0.95, weight_decay=0.01, ns_steps=5):
        super().__init__(params, dict(lr=lr, momentum=momentum, weight_decay=weight_decay, ns_steps=ns_steps))

    @staticmethod
    def _ns(G, steps):
        a, b, c = 3.4445, -4.7750, 2.0315
        X = G.float()
        tr = X.shape[0] > X.shape[1]
        if tr:
            X = X.T
        X = X / (X.norm() + 1e-7)
        for _ in range(steps):
            A = X @ X.T
            X = a * X + (b * A + c * A @ A) @ X
        return X.T if tr else X

    @torch.no_grad()
    def step(self, closure=None):
        for g in self.param_groups:
            for p in g["params"]:
                if p.grad is None:
                    continue
                st = self.state[p]
                buf = st.setdefault("buf", torch.zeros_like(p, dtype=torch.float32))
                gr = p.grad.float()
                buf.lerp_(gr, 1 - g["momentum"])
                u = self._ns(gr.lerp(buf, g["momentum"]), g["ns_steps"])
                u = u * max(1.0, p.shape[0] / p.shape[1]) ** 0.5
                p.mul_(1 - g["lr"] * g["weight_decay"])
                p.add_(u.to(p.dtype), alpha=-g["lr"])


def make_opts(m, sp, lr0):
    if sp.get("optim", "adamw") == "adamw":
        return [torch.optim.AdamW(m.parameters(), lr=lr0, betas=(0.9, 0.95), weight_decay=0.01)]  # pd-patched
    mu_ids = {id(p) for b in m.blocks for p in b.parameters() if p.ndim == 2}
    mu = [p for p in m.parameters() if id(p) in mu_ids]
    rest = [p for p in m.parameters() if id(p) not in mu_ids]
    dec = [p for p in rest if not getattr(p, "_no_decay", False) and p.ndim >= 2]
    nod = [p for p in rest if getattr(p, "_no_decay", False) or p.ndim < 2]
    adam = TG.torch.optim.AdamW([{"params": dec, "weight_decay": 0.01}, {"params": nod, "weight_decay": 0.0}],
                                lr=lr0, betas=(0.9, 0.95))
    muon = Muon(mu, lr=sp.get("muon_lr", 0.02), momentum=sp.get("muon_momentum", 0.95))
    for o, base in ((adam, lr0), (muon, sp.get("muon_lr", 0.02))):
        for g in o.param_groups:
            g["base_lr"] = base
    return [adam, muon]


def lr_factors(sp, st, steps, wu):
    """(warm-up factor, schedule factor); lr = base * w * c in this order, as train_tacgen (bit-identical floats)."""
    w = min(1.0, st / wu)
    if sp.get("lr_const"):
        return w, 1.0
    if sp.get("sched", "cosine") == "warmdown":
        fr = sp.get("warmdown_frac", 0.65); s0 = (1 - fr) * steps
        return w, (1.0 if st <= s0 else 0.1 + 0.9 * (steps - st) / (steps - s0))
    return w, (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * st / steps)))


def main():
    sp = SPEC
    random.seed(sp["seed"]); torch.manual_seed(sp["seed"])
    dev = torch.device(sp.get("device", "cuda"))
    if dev.type == "cuda":
        torch.cuda.set_per_process_memory_fraction(sp.get("vram_frac", 0.2), 0)
    out = TG.ROOT / sp["name"]; out.mkdir(parents=True, exist_ok=True)
    TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX)
    for k in ("premises", "extra", "tok", "ptr", "gmask", "init"):
        assert not sp.get(k), f"fo_train does not support {k}"
    tr = TG.load("train", sp["track"]); dv = TG.load("dev", sp["track"])
    vpath = TG.ROOT / "vocab.json"
    if vpath.exists():
        vocab = json.loads(vpath.read_text())
    else:
        vocab = TG.build_vocab(TG.load("train", "auto")); vpath.write_text(json.dumps(vocab))
    (out / "vocab.json").write_text(json.dumps(vocab))
    inv = {i: ch for ch, i in vocab.items()}
    enc = TG.encode
    nv = len(vocab) + 4
    m = TG.model_from_spec(sp, nv, vocab).to(dev)
    if sp.get("compile"):
        for b in m.blocks:
            b.compile(dynamic=True)
    rrng = random.Random(sp["seed"] + 1000)
    arng = random.Random(sp["seed"] + 2000)      # F2 augmentation stream: data order and depth draws unchanged
    aug = sp.get("augment")
    gl = sp.get("goal_loss", "none"); assert gl in ("none", "all", "sum"), gl
    n_params = sum(p.numel() for p in m.parameters())
    lr0, steps, bs, wu = sp.get("lr", 3e-4), sp.get("steps", 50000), sp.get("bs", 64), sp.get("warmup", 1000)
    opts = make_opts(m, sp, lr0)
    fp16 = sp.get("precision", "bf16") == "fp16"
    adt = torch.float16 if fp16 else torch.bfloat16
    scaler = torch.amp.GradScaler("cuda", enabled=fp16 and dev.type == "cuda")
    skipped = 0
    aug_fallback = 0                             # rev 4: augmented rows reverted for exceeding TAC_MAX (F2 only)
    drng = random.Random(7); dsub = drng.sample(dv, min(2000, len(dv)))
    dev_b = [enc(g, t, vocab) for g, t in dsub]
    dev_chars = sum(len(t) + 1 for _, t in dsub)
    em_sub = drng.sample(dv, min(100, len(dv)))
    log = open(out / "log.jsonl", "w"); t0 = time.time()
    print(f"train {len(tr)} dev {len(dv)} vocab {len(vocab)} params {n_params}", flush=True)
    ce = lambda lg, t, red: F.cross_entropy(lg.float().view(-1, nv), t.view(-1), ignore_index=-100, reduction=red)
    for st in range(1, steps + 1):
        w, c = lr_factors(sp, st, steps, wu)
        for o in opts:
            for g in o.param_groups:
                g["lr"] = g.get("base_lr", lr0) * w * c
        pairs = [random.choice(tr) for _ in range(bs)]
        if aug:
            res = [fo_augment.augment_windowed(g, t, arng, TG.TAC_MAX, p=aug.get("p", 0.5),
                                               rename=aug.get("rename", True), shuffle=aug.get("shuffle", True))
                   for g, t in pairs]
            aug_fallback += sum(fb for _, _, fb in res)
            pairs = [(g, t) for g, t, _ in res]
        exs = [enc(g, t, vocab) for g, t in pairs]
        if m.loop and sp["loop"].get("rand", True):
            m.set_r(rrng)
        for o in opts:
            o.zero_grad()
        nmb = max(1, math.ceil(m.block_apps() / sp.get("apps_per_mb", 8)))
        if sp.get("mb_sort"):
            nmb = max(nmb, int(sp["mb_sort"]))
        if nmb == 1:
            with torch.autocast(dev.type, dtype=adt, enabled=dev.type == "cuda"):
                ids, tgt, tg = batchify_fo(exs, dev, gl)
                lg = m(ids)
                if gl == "none":
                    loss = ce(lg, tgt, "mean")
                elif gl == "all":
                    loss = ce(lg, torch.where(tgt != -100, tgt, tg), "mean")
                else:
                    loss = ce(lg, tgt, "mean") + ce(lg, tg, "mean")
            ntac = int((tgt != -100).sum()); ngoal = 0 if tg is None else int((tg != -100).sum())
            scaler.scale(loss).backward()
        else:
            if sp.get("mb_sort"):
                srt = sorted(exs, key=lambda e: len(e[0])); cs = math.ceil(len(srt) / nmb)
                chunks = [srt[i * cs:(i + 1) * cs] for i in range(nmb) if srt[i * cs:(i + 1) * cs]]
            else:
                chunks = [exs[i::nmb] for i in range(nmb)]
            bts = [batchify_fo(c, dev, gl) for c in chunks]
            ntac = sum(int((t != -100).sum()) for _, t, _ in bts)
            ngoal = 0 if gl == "none" else sum(int((g != -100).sum()) for _, _, g in bts)
            lsum = 0.0
            for ids, tgt, tg in bts:
                with torch.autocast(dev.type, dtype=adt, enabled=dev.type == "cuda"):
                    lg = m(ids)
                    if gl == "none":
                        l = ce(lg, tgt, "sum") / ntac
                    elif gl == "all":
                        l = ce(lg, torch.where(tgt != -100, tgt, tg), "sum") / (ntac + ngoal)
                    else:
                        l = ce(lg, tgt, "sum") / ntac + ce(lg, tg, "sum") / max(1, ngoal)
                scaler.scale(l).backward(); lsum += float(l.detach())
            loss = torch.tensor(lsum)
        for o in opts:
            scaler.unscale_(o)
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        s_before = scaler.get_scale() if scaler.is_enabled() else None
        for o in opts:
            scaler.step(o)
        scaler.update()
        if s_before is not None and scaler.get_scale() < s_before:
            skipped += 1
        if st % sp.get("eval_every", 5000) == 0 or st == steps:
            m.eval()
            with torch.no_grad(), torch.autocast(dev.type, dtype=adt, enabled=dev.type == "cuda"):
                tot = n = 0
                for i in range(0, len(dev_b), 64):
                    ids, tgt = TG.batchify(dev_b[i:i + 64], dev)
                    tot += float(ce(m(ids), tgt, "sum")); n += int((tgt != -100).sum())
            em = None
            if st % (4 * sp.get("eval_every", 5000)) == 0 or st == steps:
                outs = TG.greedy_batch(m, [g for g, _ in em_sub], vocab, inv, dev)
                em = sum(o == t for o, (_, t) in zip(outs, em_sub)) / len(em_sub)
            m.train()
            rec = {"step": st, "loss": round(float(loss.detach()), 4), "dev_nll_char": round(tot / dev_chars, 4),
                   "dev_nll_tok": round(tot / n, 4), "dev_tok_per_tac": round(n / len(dsub), 2), "dev_em100": em,
                   "s": round(time.time() - t0), "sup_tac": ntac, "sup_goal": ngoal, "skipped": skipped}
            if aug:
                rec["aug_fallback"] = aug_fallback
            log.write(json.dumps(rec) + "\n"); log.flush(); print(json.dumps(rec), flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": sp, "n_params": n_params,
                                                 "block_apps_eval": m.block_apps(eval_depth=True), "final": rec,
                                                 "n_train": len(tr), "n_extra": 0, "skipped": skipped,
                                                 **({"aug_fallback": aug_fallback} if aug else {}),
                                                 "train_s": round(time.time() - t0)}, indent=1))


if __name__ == "__main__":
    main()
