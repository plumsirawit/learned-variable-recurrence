"""C1 fine-tune (student) and matched-compute control (Prover-Euler), per the C1 preregistration §3.5-3.6.

Reuses the bundle fit.py step semantics: rows -> bounded windows (prep.py encoding), batch rows sorted by
row_maxlen, windows sorted by length, micro-batches of 8, bf16 autocast, summed CE / labels-in-batch, grad
clip 1.0, AdamW(betas .9/.95, wd .01) resumed from the parent's pass-4 optimizer state; R-LN arms sample the
depth per step from Knuth Poisson(2) cap 6 (model.depth). Only the batch composition and schedule differ:

  * schedule: constant lr 3e-5 after a 100-step linear warmup; U = 2000 updates (prereg §3.5);
  * replay stream S: rows of the 1,160,027 v0.3.2 pair occurrences in a fresh seeded order,
    sampler.order(n_rows, REPLAY_SEED, 0) with REPLAY_SEED = 9000 + 10*parent_seed + round;
  * student batch t = 16 self-training rows + S[64t : 64t+48];
    control batch t = S[64t : 64t+64] (the same 48 replay rows plus the next 16) (prereg §3.6);
  * self rows cycle in a seeded shuffled order (random.Random(SELF_SEED)), repetition count reported;
  * depth RNG for R-LN arms: random.Random(parent_seed + 1000 + 100*round), identical for student and control.

Modes:
  --parity : one replay-only step on fit.py's first pretraining batch from the parent, computed by a verbatim
             copy of fit.py's step code (fit_ref_step) and by this script's step (ft_step); reports the loss
             difference and the max parameter difference. No checkpoint is written.
  --arm-kind student|control : run U updates and write the fine-tuned checkpoint (model + optimizer).
Aggregates only on stdout; private run log next to the checkpoint.
"""
import argparse, copy, json, math, os, random, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("--repo", required=True)
ap.add_argument("--prep", required=True, help="prep_full directory (bundle prep.py output)")
ap.add_argument("--parent", required=True, help="checkpoint .pt (pass-4 parent or round-1 output)")
ap.add_argument("--parent-seed", type=int, required=True)
ap.add_argument("--round", type=int, default=1)
ap.add_argument("--parity", action="store_true")
ap.add_argument("--arm-kind", choices=["student", "control"])
ap.add_argument("--self-pairs", help="JSONL of {'g': [goal,...], 't': tactic} (student only)")
ap.add_argument("--out", help="output checkpoint path")
ap.add_argument("--updates", type=int, default=2000)
ap.add_argument("--parent-pass4-loss", type=float, default=None, help="divergence reference (stop if > 2x)")
A = ap.parse_args()

sys.path.insert(0, A.repo)
import numpy as np
import torch
import torch.nn.functional as F
from track_d2.programme_c.model import Policy, count, depth
from track_d2.programme_c.sampler import order

GOAL, TACW = 1200, 192
SEP, EOS, UNK = 1, 2, 3
LR, WARM, B, NSELF = 3e-5, 100, 64, 16
device = torch.device("cuda:0")


def log(ev, path=None):
    print(json.dumps(ev), flush=True)
    if path:
        with open(path, "a") as f:
            f.write(json.dumps(dict(ev, t=round(time.time(), 3))) + "\n")
        os.chmod(path, 0o600)


# ---------------- data ----------------
vocab = json.load(open(os.path.join(A.prep, "vocab.json"), encoding="utf-8"))
buf = np.load(os.path.join(A.prep, "buf.npy"), mmap_mode="r")
offs = np.load(os.path.join(A.prep, "offs.npy"))
ex_row = np.load(os.path.join(A.prep, "ex_row.npy"))
ex_p = np.load(os.path.join(A.prep, "ex_p.npy"))
ex_len = np.load(os.path.join(A.prep, "ex_len.npy"))
row_maxlen = np.load(os.path.join(A.prep, "row_maxlen.npy"))
n_rows = int(len(row_maxlen))
row_start = np.zeros(n_rows + 1, dtype=np.int64)
np.cumsum(np.bincount(ex_row, minlength=n_rows), out=row_start[1:])

ck = torch.load(A.parent, map_location="cpu", weights_only=False)
arm, seed = ck["arm"], ck["seed"]
assert seed == A.parent_seed, (seed, A.parent_seed)
assert ck["vocab"] == vocab, "parent vocabulary differs from the regenerated prep vocabulary"
assert "optimizer" in ck, "parent checkpoint lacks optimizer state"


def encode_rows(pairs):
    """prep.py encoding, verbatim logic: goal = '\\n'.join(goals)[-1200:], tactic stripped, 192-cp chunks,
    SEP between, EOS only on the final chunk. Returns per-row lists of (ids, p)."""
    LUT = np.full(0x110000, UNK, dtype=np.int32)
    for ch, idx in vocab.items():
        LUT[ord(ch)] = idx

    def ids_of(s):
        if not s:
            return np.empty(0, dtype=np.int32)
        return LUT[np.frombuffer(s.encode("utf-32-le"), dtype="<u4")].astype(np.int32)
    rows = []
    for g_list, t in pairs:
        g = "\n".join(g_list)
        t = t.strip()
        g_ids = ids_of(g[-GOAL:] if len(g) > GOAL else g)
        t_ids = ids_of(t)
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


# ---------------- steps ----------------
def fit_ref_step(model, opt, indexes, lr, r_now=None):
    """VERBATIM copy of the bundle fit.py step body (lines 'step += 1' .. 'opt.step()'), parity reference only.
    indexes = replay row ids of one batch."""
    opt.param_groups[0]["lr"] = lr
    if r_now is not None:
        model.r_now = r_now
    opt.zero_grad(set_to_none=True)
    indexes = sorted(indexes, key=row_maxlen.__getitem__)
    ex_ids = []
    for r in indexes:
        s, e = row_start[r], row_start[r + 1]
        ex_ids.extend(range(s, e))
    ex_ids.sort(key=lambda x: ex_len[x])
    labels = int(sum(ex_len[x] - ex_p[x] for x in ex_ids))
    running = torch.zeros((), device=device)
    for off in range(0, len(ex_ids), 8):
        mb = ex_ids[off:off + 8]
        T = max(int(ex_len[x]) for x in mb)
        ids_t = torch.full((len(mb), T), 0, dtype=torch.long)
        tgt_t = torch.full((len(mb), T), -100, dtype=torch.long)
        for i, x in enumerate(mb):
            s = int(offs[x]); e = int(offs[x + 1])
            seq = buf[s:e]
            ids_t[i, :len(seq)] = torch.from_numpy(seq.astype(np.int64))
            p = int(ex_p[x])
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


def ft_step(model, opt, batch_rows, lr, r_now=None):
    """This script's step: batch_rows = list of (sort_key, windows) for replay and self rows alike."""
    opt.param_groups[0]["lr"] = lr
    if r_now is not None:
        model.r_now = r_now
    opt.zero_grad(set_to_none=True)
    batch_rows = sorted(batch_rows, key=lambda rw: rw[0])           # fit.py: rows sorted by row_maxlen
    wins = [w for _, ws in batch_rows for w in ws]
    wins.sort(key=lambda w: len(w[0]))                               # fit.py: windows sorted by length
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


def load_model_opt():
    m = Policy(arm, vocab).to(device).train()
    m.load_state_dict(ck["model"])
    assert sum(p.numel() for p in m.parameters()) == count(arm, len(vocab) + 4)
    o = torch.optim.AdamW(m.parameters(), lr=LR, betas=(.9, .95), weight_decay=.01)
    o.load_state_dict(ck["optimizer"])
    return m, o


# ---------------- parity ----------------
if A.parity:
    first = order(n_rows, seed, 0)[:B]                              # fit.py's first pretraining batch rows
    r_now = depth(random.Random(seed + 1000)) if arm.startswith("R-") else None
    out = {"mode": "parity", "arm": arm, "seed": seed, "torch": torch.__version__,
           "device": torch.cuda.get_device_name(0)}
    for lr in (LR, LR / WARM):                                       # constant-phase and first-warmup-step lr
        torch.manual_seed(0); m1, o1 = load_model_opt()
        torch.manual_seed(0); m2, o2 = load_model_opt()
        l1 = fit_ref_step(m1, o1, list(first), lr, r_now)
        l2 = ft_step(m2, o2, [(int(row_maxlen[r]), replay_windows(r)) for r in first], lr, r_now)
        torch.manual_seed(0); m3, o3 = load_model_opt()
        l3 = fit_ref_step(m3, o3, list(first), lr, r_now)            # noise floor: reference run twice
        p1 = torch.cat([p.detach().float().flatten() for p in m1.parameters()])
        p2 = torch.cat([p.detach().float().flatten() for p in m2.parameters()])
        p3 = torch.cat([p.detach().float().flatten() for p in m3.parameters()]); del m3, o3
        m0, _ = load_model_opt()
        p0 = torch.cat([p.detach().float().flatten() for p in m0.parameters()]); del m0
        u1, u2 = p1 - p0, p2 - p0                                    # the two updates
        out[f"lr={lr:g}"] = {"loss_ref": l1, "loss_ft": l2, "loss_abs_diff": abs(l1 - l2),
                             "update_max_abs_ref": float(u1.abs().max()),
                             "update_max_abs_diff": float((u1 - u2).abs().max()),
                             "update_rel_l2_diff": float((u1 - u2).norm() / u1.norm().clamp_min(1e-30)),
                             "params_identical": bool(torch.equal(p1, p2)),
                             "noise_floor_loss_abs_diff": abs(l1 - l3),
                             "noise_floor_update_max_abs_diff": float(((p1 - p0) - (p3 - p0)).abs().max()),
                             "noise_floor_update_rel_l2_diff": float(((p1 - p3)).norm() / u1.norm().clamp_min(1e-30))}
        del m1, m2, o1, o2
        torch.cuda.empty_cache()
    log(out)
    sys.exit(0)

# ---------------- fine-tune / control ----------------
assert A.arm_kind and A.out
RUNLOG = A.out + ".run_log.jsonl"
replay_seed = 9000 + 10 * seed + A.round
S = order(n_rows, replay_seed, 0)
need = B * A.updates
assert len(S) >= need, (len(S), need)
self_rows = []
if A.arm_kind == "student":
    pairs = [(r["g"], r["t"]) for r in (json.loads(l) for l in open(A.self_pairs))]
    self_rows = [(max(len(s) for s, _ in ws), ws) for ws in encode_rows(pairs)]
    assert self_rows, "no self-training pairs"
    self_order = list(range(len(self_rows)))
    random.Random(7919 * (10 * seed + A.round)).shuffle(self_order)
rng = random.Random(seed + 1000 + 100 * A.round)
model, opt = load_model_opt()
log({"event": "launch", "kind": A.arm_kind, "arm": arm, "seed": seed, "round": A.round, "updates": A.updates,
     "replay_seed": replay_seed, "self_pairs": len(self_rows), "lr": LR, "warmup": WARM, "batch": B}, RUNLOG)
t0 = time.time(); losses = []; self_used = 0
for t in range(A.updates):
    step = t + 1
    lr = LR * min(1.0, step / WARM)
    r_now = depth(rng) if arm.startswith("R-") else None
    block = S[B * t:B * t + B]
    if A.arm_kind == "student":
        rep = block[:B - NSELF]
        sel = [self_rows[self_order[(self_used + i) % len(self_rows)]] for i in range(NSELF)]
        self_used += NSELF
        rows = [(int(row_maxlen[r]), replay_windows(r)) for r in rep] + sel
    else:
        rows = [(int(row_maxlen[r]), replay_windows(r)) for r in block]
    v = ft_step(model, opt, rows, lr, r_now)
    losses.append(v)
    if step % 100 == 0 or step == A.updates:
        m100 = sum(losses[-100:]) / len(losses[-100:])
        log({"event": "step", "step": step, "loss_mean100": round(m100, 6), "lr": lr,
             "wall_s": round(time.time() - t0, 1)}, RUNLOG)
        if A.parent_pass4_loss and m100 > 2 * A.parent_pass4_loss:
            log({"event": "diverged", "step": step, "loss_mean100": m100, "ref": A.parent_pass4_loss}, RUNLOG)
            sys.exit(3)
st = {"arm": arm, "seed": seed, "pass": 4, "step": ck.get("step"), "vocab": vocab, "vocab_size": len(vocab),
      "settings": dict(ck.get("settings", {}), c1={"kind": A.arm_kind, "round": A.round, "updates": A.updates,
                                                   "lr": LR, "warmup": WARM, "batch": B, "self_per_batch": NSELF,
                                                   "replay_seed": replay_seed}),
      "model": model.state_dict(), "optimizer": opt.state_dict()}
tmp = A.out + ".tmp"
torch.save(st, tmp); os.replace(tmp, A.out); os.chmod(A.out, 0o600)
m2 = Policy(arm, vocab); m2.load_state_dict(torch.load(A.out, map_location="cpu", weights_only=False)["model"])
reps = (self_used / len(self_rows)) if self_rows else 0
log({"event": "done", "kind": A.arm_kind, "steps": A.updates, "final_loss_mean100": round(sum(losses[-100:]) / 100, 6),
     "self_repetitions": round(reps, 2), "wall_s": round(time.time() - t0, 1), "reload_verified": True,
     "peak_alloc_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2)}, RUNLOG)
