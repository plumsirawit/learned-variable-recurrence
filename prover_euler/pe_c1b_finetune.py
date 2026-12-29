"""C1b fine-tune (student, with lr choice and early stopping) and matched control (frozen prereg 13228254 §3.5-3.6).

Step semantics are the C1 script's (pe_c1_finetune.py ft_step, parity-checked against the bundle fit.py): prep.py
windows, rows sorted by max window length, windows sorted by length, micro-batches of 8, bf16 autocast, summed CE /
labels-in-batch, clip 1.0, AdamW(.9/.95, wd .01). R-LN depth per step from model.depth with
random.Random(parent_seed + 1000 + 100*round), identical for every lr and for the control.
C1b changes, all from the frozen prereg:
  * every round restarts from the pretrained parent (pass-4 weights + pass-4 AdamW state);
  * batch 64: student = 48 self rows + replay S[64t : 64t+16]; control = replay S[64t : 64t+64], where
    S = sampler.order(n_rows, 20261231 + round, 0) over the v0.3.2 occurrences (same stream for both arms);
  * self rows: one epoch = a fresh random.Random(SELF_SEED + epoch) permutation, SELF_SEED = 7919*(10*seed+round);
  * U_max = max(50, ceil(4 * N_self / 48)); 20-update linear warmup to lr_peak, cosine to 0 at U_max;
  * lr_peak in {3e-6, 1e-5}; C1b-val NLL (fp32, eval mode, pooled nats/token over all tactic tokens, the D2 metric)
    every ceil(U_max/8) updates and at U_max; update 0 (the parent) is scored as the reference only;
  * student = (lr, checkpoint) with the lowest C1b-val NLL; ties within 1e-4 -> lower lr, then earlier checkpoint;
  * divergence (prereg §5): non-finite loss, or every checkpoint of both lrs > parent + 0.1 -> flagged; the best
    checkpoint is still the student;
  * control: same lr_peak, schedule and U_max, stopped at the student's selected update count, no selection.
Aggregates on stdout; private run log next to the output.
"""
import argparse, json, math, os, random, shutil, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("--repo", required=True)
ap.add_argument("--prep", required=True)
ap.add_argument("--parent", required=True)
ap.add_argument("--parent-seed", type=int, required=True)
ap.add_argument("--round", type=int, required=True)
ap.add_argument("--kind", choices=["student", "control"], required=True)
ap.add_argument("--self-pairs")
ap.add_argument("--val", required=True, help="C1b-val pairs JSONL {g, t}")
ap.add_argument("--select", help="control: the student's selection JSON")
ap.add_argument("--out", required=True, help="output checkpoint .pt (selection JSON goes to OUT.select.json)")
ap.add_argument("--tmp", required=True)
ap.add_argument("--lrs", default="3e-6,1e-5")
A = ap.parse_args()

sys.path.insert(0, A.repo)
import numpy as np
import torch
import torch.nn.functional as F
from track_d2.programme_c.model import Policy, count, depth
from track_d2.programme_c.sampler import order

GOAL, TACW = 1200, 192
PAD, SEP, EOS, UNK = 0, 1, 2, 3
B, NSELF, WARM = 64, 48, 20
REPLAY_SEED = 20261231 + A.round
device = torch.device("cuda:0")
RUNLOG = A.out + ".run_log.jsonl"


def log(ev):
    print(json.dumps(ev), flush=True)
    with open(RUNLOG, "a") as f:
        f.write(json.dumps(dict(ev, t=round(time.time(), 3))) + "\n")
    os.chmod(RUNLOG, 0o600)


vocab = json.load(open(os.path.join(A.prep, "vocab.json"), encoding="utf-8"))
buf = np.load(os.path.join(A.prep, "buf.npy"), mmap_mode="r")
offs = np.load(os.path.join(A.prep, "offs.npy"))
ex_row = np.load(os.path.join(A.prep, "ex_row.npy"))
ex_p = np.load(os.path.join(A.prep, "ex_p.npy"))
row_maxlen = np.load(os.path.join(A.prep, "row_maxlen.npy"))
n_rows = int(len(row_maxlen))
row_start = np.zeros(n_rows + 1, dtype=np.int64)
np.cumsum(np.bincount(ex_row, minlength=n_rows), out=row_start[1:])

ck = torch.load(A.parent, map_location="cpu", weights_only=False)
arm, seed = ck["arm"], ck["seed"]
assert seed == A.parent_seed and ck["vocab"] == vocab and "optimizer" in ck

LUT = np.full(0x110000, UNK, dtype=np.int32)
for ch, idx in vocab.items():
    LUT[ord(ch)] = idx


def ids_of(s):
    if not s:
        return np.empty(0, dtype=np.int32)
    return LUT[np.frombuffer(s.encode("utf-32-le"), dtype="<u4")].astype(np.int32)


def encode_rows(pairs):
    """prep.py encoding (as pe_c1_finetune.encode_rows)."""
    rows = []
    for g_list, t in pairs:
        g = "\n".join(g_list); t = t.strip()
        g_ids = ids_of(g[-GOAL:] if len(g) > GOAL else g); t_ids = ids_of(t)
        K = max(1, (len(t_ids) + TACW - 1) // TACW)
        wins = []
        for k in range(K):
            chunk = t_ids[k * TACW:(k + 1) * TACW]
            ex = np.concatenate([g_ids, np.array([SEP], np.int32), chunk,
                                 np.array([EOS], np.int32) if k == K - 1 else np.empty(0, np.int32)])
            wins.append((ex, len(g_ids) + 1))
        rows.append(wins)
    return rows


def replay_windows(r):
    return [(np.asarray(buf[int(offs[x]):int(offs[x + 1])]), int(ex_p[x])) for x in range(row_start[r], row_start[r + 1])]


def ft_step(model, opt, batch_rows, lr, r_now=None):
    """Verbatim pe_c1_finetune.ft_step."""
    opt.param_groups[0]["lr"] = lr
    if r_now is not None:
        model.r_now = r_now
    opt.zero_grad(set_to_none=True)
    batch_rows = sorted(batch_rows, key=lambda rw: rw[0])
    wins = [w for _, ws in batch_rows for w in ws]
    wins.sort(key=lambda w: len(w[0]))
    labels = int(sum(len(seq) - p for seq, p in wins))
    running = torch.zeros((), device=device)
    for off in range(0, len(wins), 8):
        mb = wins[off:off + 8]
        T = max(len(seq) for seq, _ in mb)
        ids_t = torch.full((len(mb), T), 0, dtype=torch.long)
        tgt_t = torch.full((len(mb), T), -100, dtype=torch.long)
        for i, (seq, p) in enumerate(mb):
            ids_t[i, :len(seq)] = torch.from_numpy(seq.astype(np.int64))
            tgt_t[i, p - 1:len(seq) - 1] = torch.from_numpy(seq[p:].astype(np.int64))
        ids_t = ids_t.to(device); tgt_t = tgt_t.to(device)
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=True):
            logits = model(ids_t)
            loss = F.cross_entropy(logits.flatten(0, 1), tgt_t.flatten(),
                                   reduction="sum", ignore_index=-100) / labels
        loss.backward()
        running += loss.detach()
    value = running.item()
    if not math.isfinite(value):
        raise ArithmeticError("nonfinite loss")
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
    opt.step()
    return value


val_wins = sorted((w for ws in encode_rows([(r["g"], r["t"]) for r in map(json.loads, open(A.val, encoding="utf-8"))])
                   for w in ws), key=lambda w: len(w[0]))


@torch.no_grad()
def val_nll(model, bs=64):
    """D2 metric on C1b-val: fp32, eval mode (R-LN at its eval depth), pooled nats per tactic token."""
    model.eval()
    s = 0.0; n = 0
    for b0 in range(0, len(val_wins), bs):
        mb = val_wins[b0:b0 + bs]; T = max(len(q) for q, _ in mb)
        ids = torch.full((len(mb), T), PAD, dtype=torch.long)
        tgt = torch.full((len(mb), T), -100, dtype=torch.long)
        for i, (q, p) in enumerate(mb):
            ids[i, :len(q)] = torch.from_numpy(q.astype(np.int64))
            tgt[i, p - 1:len(q) - 1] = torch.from_numpy(q[p:].astype(np.int64))
        lg = model(ids.to(device)).float()
        s += float(F.cross_entropy(lg.flatten(0, 1), tgt.to(device).flatten(), reduction="sum", ignore_index=-100))
        n += int((tgt >= 0).sum())
    model.train()
    return s / n


def load_model_opt():
    m = Policy(arm, vocab).to(device).train()
    m.load_state_dict(ck["model"])
    assert sum(p.numel() for p in m.parameters()) == count(arm, len(vocab) + 4)
    o = torch.optim.AdamW(m.parameters(), lr=1e-5, betas=(.9, .95), weight_decay=.01)
    o.load_state_dict(ck["optimizer"])
    return m, o


def lr_at(step, peak, umax):
    if step <= WARM:
        return peak * step / WARM
    return peak * 0.5 * (1 + math.cos(math.pi * (step - WARM) / max(1, umax - WARM)))


def save(model, path, extra):
    st = {"arm": arm, "seed": seed, "pass": 4, "step": ck.get("step"), "vocab": vocab, "vocab_size": len(vocab),
          "settings": dict(ck.get("settings", {}), c1b=extra), "model": model.state_dict()}
    torch.save(st, path + ".tmp"); os.replace(path + ".tmp", path); os.chmod(path, 0o600)


S = order(n_rows, REPLAY_SEED, 0)
t0 = time.time()
if A.kind == "student":
    pairs = [(r["g"], r["t"]) for r in map(json.loads, open(A.self_pairs, encoding="utf-8"))]
    self_rows = [(max(len(s) for s, _ in ws), ws) for ws in encode_rows(pairs)]
    N = len(self_rows); assert N > 0
    UMAX = max(50, math.ceil(4 * N / NSELF)); EVERY = math.ceil(UMAX / 8)
    evals = sorted(set(list(range(EVERY, UMAX + 1, EVERY)) + [UMAX]))
    SELF_SEED = 7919 * (10 * seed + A.round)
    m0, _ = load_model_opt(); parent_nll = val_nll(m0); del m0
    log({"event": "launch", "kind": "student", "arm": arm, "seed": seed, "round": A.round, "n_self": N,
         "u_max": UMAX, "eval_every": EVERY, "replay_seed": REPLAY_SEED, "val_windows": len(val_wins),
         "parent_val_nll": round(parent_nll, 6)})
    cands, nonfinite = [], False
    for lr_s in A.lrs.split(","):
        peak = float(lr_s)
        model, opt = load_model_opt(); rng = random.Random(seed + 1000 + 100 * A.round)
        epoch, perm, used, losses = 0, [], 0, []
        try:
            for t in range(UMAX):
                step = t + 1
                r_now = depth(rng) if arm.startswith("R-") else None
                sel = []
                while len(sel) < NSELF:
                    if used >= len(perm):
                        perm = list(range(N)); random.Random(SELF_SEED + epoch).shuffle(perm); epoch += 1; used = 0
                    sel.append(self_rows[perm[used]]); used += 1
                rows = [(int(row_maxlen[r]), replay_windows(r)) for r in S[B * t:B * t + B - NSELF]] + sel
                losses.append(ft_step(model, opt, rows, lr_at(step, peak, UMAX), r_now))
                if step in evals:
                    v = val_nll(model)
                    p = os.path.join(A.tmp, f"cand_{lr_s}_{step}.pt")
                    save(model, p, {"kind": "student", "round": A.round, "lr_peak": peak, "update": step, "u_max": UMAX})
                    cands.append({"lr": peak, "u": step, "val": v, "path": p})
                    log({"event": "eval", "lr": peak, "step": step, "val_nll": round(v, 6),
                         "train_loss_mean": round(sum(losses[-EVERY:]) / len(losses[-EVERY:]), 6),
                         "self_epochs": round(step * NSELF / N, 2), "wall_s": round(time.time() - t0, 1)})
        except (ArithmeticError, RuntimeError) as e:
            nonfinite = True
            log({"event": "nonfinite", "lr": peak, "step": step, "err": str(e)[:200]})
        del model, opt; torch.cuda.empty_cache()
    best = min(c["val"] for c in cands)
    pick = sorted((c for c in cands if c["val"] <= best + 1e-4), key=lambda c: (c["lr"], c["u"]))[0]
    diverged = nonfinite or all(c["val"] > parent_nll + 0.1 for c in cands)
    shutil.copyfile(pick["path"], A.out + ".tmp"); os.replace(A.out + ".tmp", A.out); os.chmod(A.out, 0o600)
    sel = {"lr_peak": pick["lr"], "update": pick["u"], "val_nll": pick["val"], "parent_val_nll": parent_nll,
           "u_max": UMAX, "n_self": N, "diverged": diverged, "nonfinite": nonfinite,
           "candidates": [{k: c[k] for k in ("lr", "u", "val")} for c in cands]}
    json.dump(sel, open(A.out + ".select.json", "w")); os.chmod(A.out + ".select.json", 0o600)
    log(dict(event="selected", **{k: v for k, v in sel.items() if k != "candidates"}, wall_s=round(time.time() - t0, 1)))
else:
    sel = json.load(open(A.select))
    peak, U, UMAX = sel["lr_peak"], sel["update"], sel["u_max"]
    model, opt = load_model_opt(); rng = random.Random(seed + 1000 + 100 * A.round)
    log({"event": "launch", "kind": "control", "arm": arm, "seed": seed, "round": A.round, "lr_peak": peak,
         "updates": U, "u_max": UMAX, "replay_seed": REPLAY_SEED})
    losses = []
    for t in range(U):
        step = t + 1
        r_now = depth(rng) if arm.startswith("R-") else None
        rows = [(int(row_maxlen[r]), replay_windows(r)) for r in S[B * t:B * t + B]]
        losses.append(ft_step(model, opt, rows, lr_at(step, peak, UMAX), r_now))
    v = val_nll(model)
    save(model, A.out, {"kind": "control", "round": A.round, "lr_peak": peak, "update": U, "u_max": UMAX})
    log({"event": "done", "kind": "control", "updates": U, "val_nll": round(v, 6),
         "final_loss_mean": round(sum(losses[-50:]) / len(losses[-50:]), 6), "wall_s": round(time.time() - t0, 1)})
