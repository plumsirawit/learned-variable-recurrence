#!/usr/bin/env python3
"""January pretraining runner (Eigen's runner-prep note, 31 Dec 2026). torchrun-launched DDP, any size, any optimizer.

Model: the unchanged TacGen / TacGenD classes (pd_fp16/train_tacgen.py + pd_tacgen.py), so checkpoints load into the
evaluation harness (pe_kvpolicy.py). GOAL window 1,200 characters (target-preserving projection, jdata.py), TAC_MAX 192.
  --arch rln_inj: prelude `pre` blocks, `core` shared blocks looped r times with gated input injection + loop LayerNorm,
                  coda `coda` blocks. Training r ~ 1 + Poisson(r_mean - 1), capped at r_max (same r on every rank,
                  a pure function of (seed, step)); evaluation r = r_mean.
  --arch dense:   `blocks` blocks.
Precision: bf16 autocast, fp32 master weights, no GradScaler. Loss: whole-batch character-weighted CE on tactic + EOS
positions (sum over the GLOBAL batch / global supervised count, across ranks and micro-batches). Global grad-norm clip 1.0.
Optimizers: --optim adamw (betas 0.9/0.95, wd 0.01, gamma no decay) | muon (as scripts/fo_train.py: Muon on 2-D block
weights, AdamW on the rest). Schedule: linear warm-up, cosine to 0.1x.
Checkpoints: one consolidated file per save (model, optimizer(s), step, all RNG, every rank's data-stream state);
keep the last 3; at the end write weights.pt (final), weights_avg3.pt (mean of the last 3 saved weights), the final
optimizer state (ckpt kept), spec.json, vocab.json. Exact resume: --resume picks the newest checkpoint.
Logs: one JSONL per run (rank 0)."""
import argparse
import glob
import json
import math
import os
import queue
import random
import sys
import threading
import time
import zlib
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "pd_fp16"))
import jdata as J  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True); ap.add_argument("--run-root", required=True)
ap.add_argument("--data-root", default="/cluster/project/math/spongnakintr/lvr-v06")
ap.add_argument("--aux", required=True); ap.add_argument("--weights", default=None)
ap.add_argument("--overlay", default=None, help="v0.6 sparse hygiene/holdout overlay dir (not needed when the data carries the flag columns)")
ap.add_argument("--arch", choices=["rln_inj", "dense"], required=True)
ap.add_argument("--d", type=int, default=1280); ap.add_argument("--heads", type=int, default=10)
ap.add_argument("--ffn", type=int, default=0, help="0 = 4*d")
ap.add_argument("--blocks", type=int, default=8); ap.add_argument("--pre", type=int, default=2)
ap.add_argument("--core", type=int, default=4); ap.add_argument("--coda", type=int, default=2)
ap.add_argument("--r-mean", type=int, default=3); ap.add_argument("--r-max", type=int, default=6)
ap.add_argument("--steps", type=int, default=1000); ap.add_argument("--rows-per-rank", type=int, default=256)
ap.add_argument("--mb-tokens", type=int, default=16384, help="micro-batch token budget (rows x padded length)")
ap.add_argument("--mb-token-apps", type=int, default=0, help="if > 0: budget in token x block-applications; per-step token budget = this / apps (constant activation memory for any r)")
ap.add_argument("--lr", type=float, default=3e-4); ap.add_argument("--warmup", type=int, default=500)
ap.add_argument("--optim", choices=["adamw", "muon"], default="adamw")
ap.add_argument("--muon-lr", type=float, default=0.02); ap.add_argument("--muon-momentum", type=float, default=0.95)
ap.add_argument("--clip", type=float, default=1.0); ap.add_argument("--act-ckpt", action="store_true")
ap.add_argument("--save-every", type=int, default=1000); ap.add_argument("--keep", type=int, default=3)
ap.add_argument("--eval-every", type=int, default=1000); ap.add_argument("--log-every", type=int, default=10)
ap.add_argument("--seed", type=int, default=1); ap.add_argument("--resume", action="store_true")
ap.add_argument("--stop-after", type=int, default=0, help="debug: save and exit after this many steps in this process")
ap.add_argument("--max-minutes", type=float, default=0, help="save and exit cleanly after this wall time")
ap.add_argument("--deterministic", action="store_true")
ap.add_argument("--strict-det", action="store_true", help="deterministic algorithms without warn_only (errors on ops lacking one)")
ap.add_argument("--buffer", type=int, default=16384)
ap.add_argument("--peak-tflops", type=float, default=165.2, help="per-GPU bf16 dense peak for MFU (RTX 4090 spec sheet)")
ap.add_argument("--no-final", action="store_true", help="skip final artefacts (throughput runs)")
A = ap.parse_args()

# ---------------------------------------------------------------- distributed setup
dist.init_process_group("nccl" if torch.cuda.is_available() else "gloo")
RANK, WORLD = dist.get_rank(), dist.get_world_size()
LOCAL = int(os.environ.get("LOCAL_RANK", 0))
dev = torch.device("cuda", LOCAL) if torch.cuda.is_available() else torch.device("cpu")
if dev.type == "cuda":
    torch.cuda.set_device(dev)
if A.deterministic:
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    torch.use_deterministic_algorithms(True, warn_only=not A.strict_det)
    torch.backends.cudnn.benchmark = False
torch.backends.cuda.matmul.allow_tf32 = True

sys.argv = [sys.argv[0]]                    # train_tacgen reads argv[1] at import
import train_tacgen as TG  # noqa: E402
import pd_tacgen  # noqa: E402,F401  (registers the inj family)
TG.GOAL_MAX, TG.TAC_MAX = J.W_DEFAULT, 192   # rope buffers sized for 1,200 + 192 + 2
TG.AMP_DTYPE = torch.bfloat16

out = Path(A.run_root) / A.name
if RANK == 0:
    out.mkdir(parents=True, exist_ok=True); os.chmod(out, 0o700)
dist.barrier()
vocab = J.load_vocab(os.path.join(A.aux, "vocab.json")); NV = len(vocab) + 4
ffn = A.ffn or 4 * A.d
if A.arch == "rln_inj":
    spec = {"d": A.d, "h": A.heads, "ffn": ffn, "L": A.pre + A.core + A.coda,
            "loop": {"pre": A.pre, "core": A.core, "coda": A.coda, "r": A.r_mean, "ln": True}, "pd": "inj"}
else:
    spec = {"d": A.d, "h": A.heads, "ffn": ffn, "L": A.blocks}
spec.update({"goal_max": J.W_DEFAULT, "tac_max": 192, "projection": J.TP_VERSION, "r_max": A.r_max,
             "precision": "bf16-autocast/fp32-master", "optim": A.optim, "arch": A.arch})
torch.manual_seed(A.seed)                    # identical init on every rank
m = TG.model_from_spec(spec, NV, vocab).to(dev)
NPARAM = sum(p.numel() for p in m.parameters())

# ---------------------------------------------------------------- activation checkpointing
if A.act_ckpt:
    import torch.utils.checkpoint as CK
    _bf = TG.Block.forward

    def _ckpt_forward(self, x, rope, mask=None, kv=None):
        if self.training and kv is None:
            return CK.checkpoint(_bf, self, x, rope, mask, use_reentrant=False)
        return _bf(self, x, rope, mask, kv)
    TG.Block.forward = _ckpt_forward

ddp = torch.nn.parallel.DistributedDataParallel(m, device_ids=[LOCAL] if dev.type == "cuda" else None,
                                                broadcast_buffers=False, gradient_as_bucket_view=True)


# ---------------------------------------------------------------- optimizer and schedule
class Muon(torch.optim.Optimizer):
    """Copy of scripts/fo_train.py Muon (main): momentum + Nesterov, 5 Newton-Schulz steps in fp32, decoupled wd."""

    def __init__(self, params, lr=0.02, momentum=0.95, weight_decay=0.01, ns_steps=5):
        super().__init__(params, dict(lr=lr, momentum=momentum, weight_decay=weight_decay, ns_steps=ns_steps))

    @staticmethod
    def _ns(G, steps):
        a, b, c = 3.4445, -4.7750, 2.0315
        X = G.float(); tr = X.shape[0] > X.shape[1]
        if tr:
            X = X.T
        X = X / (X.norm() + 1e-7)
        for _ in range(steps):
            Am = X @ X.T
            X = a * X + (b * Am + c * Am @ Am) @ X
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


def make_opts():
    if A.optim == "adamw":
        dec = [p for p in m.parameters() if not getattr(p, "_no_decay", False)]
        nod = [p for p in m.parameters() if getattr(p, "_no_decay", False)]
        o = torch.optim.AdamW([{"params": dec, "weight_decay": 0.01}] + ([{"params": nod, "weight_decay": 0.0}] if nod else []),
                              lr=A.lr, betas=(0.9, 0.95))
        for g in o.param_groups:
            g["base_lr"] = A.lr
        return [o]
    mu_ids = {id(p) for b in m.blocks for p in b.parameters() if p.ndim == 2}
    mu = [p for p in m.parameters() if id(p) in mu_ids]
    rest = [p for p in m.parameters() if id(p) not in mu_ids]
    dec = [p for p in rest if not getattr(p, "_no_decay", False) and p.ndim >= 2]
    nod = [p for p in rest if getattr(p, "_no_decay", False) or p.ndim < 2]
    adam = torch.optim.AdamW([{"params": dec, "weight_decay": 0.01}, {"params": nod, "weight_decay": 0.0}],
                             lr=A.lr, betas=(0.9, 0.95))
    muon = Muon(mu, lr=A.muon_lr, momentum=A.muon_momentum)
    for o, base in ((adam, A.lr), (muon, A.muon_lr)):
        for g in o.param_groups:
            g["base_lr"] = base
    return [adam, muon]


opts = make_opts()


def set_lr(step):
    w = min(1.0, step / max(1, A.warmup))
    c = 0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(step, A.steps) / A.steps))
    for o in opts:
        for g in o.param_groups:
            g["lr"] = g["base_lr"] * w * c
    return w * c


def r_for_step(step):
    """r ~ 1 + Poisson(r_mean - 1), capped at r_max; identical on every rank (pure function of seed and step)."""
    rng = random.Random(A.seed * 1_000_003 + step)
    lam = A.r_mean - 1; k, p, L = 0, 1.0, math.exp(-lam)
    while True:
        p *= rng.random()
        if p <= L:
            break
        k += 1
    return max(1, min(A.r_max, 1 + k))


# ---------------------------------------------------------------- FLOPs (analytic, real tokens)
def fwd_flops_per_token(T, apps):
    d, f = A.d, ffn
    per_block = 2 * (4 * d * d + 2 * d * f) + 2 * 2 * T * d       # matmuls + attention scores/values (full T)
    return apps * per_block + 2 * d * NV


# ---------------------------------------------------------------- data producer thread
class Producer(threading.Thread):
    def __init__(self, stream, rows, depth=6):
        super().__init__(daemon=True)
        self.s, self.rows, self.q, self.stop = stream, rows, queue.Queue(depth), False

    def run(self):
        while not self.stop:
            b = self.s.batch(self.rows)
            self.q.put((b, self.s.state()))


def micro_batches(exs, budget):
    """Length-sorted (descending) greedy packing under the token budget; deterministic."""
    srt = sorted(exs, key=lambda e: -len(e[0]))
    mbs, cur = [], []
    for e in srt:
        L = len(e[0])
        if cur and max(len(cur[0][0]), L) * (len(cur) + 1) > budget:
            mbs.append(cur); cur = []
        cur.append(e)
    if cur:
        mbs.append(cur)
    return mbs


def batchify(exs):
    T = max(len(s) for s, _ in exs)
    ids = torch.zeros((len(exs), T), dtype=torch.long)
    tgt = torch.full((len(exs), T), -100, dtype=torch.long)
    for i, (s, p) in enumerate(exs):
        st = torch.from_numpy(s.astype(np.int64))
        ids[i, :len(s)] = st
        tgt[i, p - 1:len(s) - 1] = st[p:]
    return ids.to(dev, non_blocking=True), tgt.to(dev, non_blocking=True)


# ---------------------------------------------------------------- dev set
dev_rows = [json.loads(l) for l in open(os.path.join(A.aux, "dev.jsonl"))]
dev_enc = [J.encode(r["goal"], r["tactic"], vocab) for r in dev_rows]
dev_enc = dev_enc[RANK::WORLD]


@torch.no_grad()
def dev_nll():
    m.eval(); tot = torch.zeros(2, dtype=torch.float64, device=dev)
    for i in range(0, len(dev_enc), 32):
        ids, tgt = batchify(dev_enc[i:i + 32])
        with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
            lg = m(ids)
        tot[0] += F.cross_entropy(lg.float().view(-1, NV), tgt.view(-1), ignore_index=-100, reduction="sum").double()
        tot[1] += (tgt != -100).sum()
    dist.all_reduce(tot); m.train()
    return float(tot[0] / tot[1])


@torch.no_grad()
def telemetry():
    """bf16 stability tracking for R-LN-inj at eval: gamma norms and the recurrent relative step
    ||H[t+1]-H[t]|| / ||H[t]|| for t = 0..r_eval-1 (H[0] = state after the prelude, H[t] = loop_ln output), over real
    tokens of the first 32 dev rows of this rank (eval mode, r = r_eval). Empty for dense models."""
    if not hasattr(m, "gamma"):
        return {}
    out = {"gamma_l2": float(m.gamma.float().norm()), "gamma_max": float(m.gamma.float().abs().max())}
    m.eval()
    ids, tgt = batchify(dev_enc[:32])
    real = (ids != 0).unsqueeze(-1).float()
    a, nb = m.loop["pre"], m.loop["core"]; bl = list(m.blocks)
    with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
        x = m.emb(ids)
        for b in bl[:a]:
            x = b(x, m.rope)
        h0 = x; steps = []
        for _ in range(m.r_eval):
            y = x + m.gamma * h0 if m.pd == "inj" else x
            for b in bl[a:a + nb]:
                y = b(y, m.rope)
            xn = m.loop_ln(y)
            steps.append(float(((xn.float() - x.float()) * real).norm() / ((x.float() * real).norm() + 1e-12)))
            x = xn
    m.train()
    out["rec_rel_step"] = [round(v, 6) for v in steps]
    return out


# ---------------------------------------------------------------- checkpoint I/O
def ckpt_paths():
    return sorted(glob.glob(str(out / "ckpt_*.pt")), key=lambda p: int(Path(p).stem.split("_")[1]))


def is_sched(step):
    return step % A.save_every == 0 or step == A.steps


def save(step, data_state, final=False):
    states = [None] * WORLD
    dist.all_gather_object(states, {"data": data_state, "py": random.getstate(), "np": np.random.get_state(),
                                    "torch": torch.get_rng_state(),
                                    "cuda": torch.cuda.get_rng_state(dev) if dev.type == "cuda" else None})
    if RANK == 0:
        blob = {"step": step, "spec": spec, "args": vars(A), "model": m.state_dict(),
                "opts": [o.state_dict() for o in opts], "ranks": states, "world": WORLD}
        tmp = out / f"ckpt_{step}.pt.part"; torch.save(blob, tmp); os.replace(tmp, out / f"ckpt_{step}.pt")
        ps = ckpt_paths()                       # keep the last `keep` SCHEDULED checkpoints + the newest one (a stop save)
        sched = [p for p in ps if is_sched(int(Path(p).stem.split("_")[1]))]
        keep = set(sched[-A.keep:]) | {ps[-1]}
        for p in ps:
            if p not in keep:
                os.remove(p)
        logf.write(json.dumps({"event": "save", "step": step, "kept": [Path(p).name for p in ckpt_paths()]}) + "\n"); logf.flush()
    dist.barrier()


def finalize(step):
    if RANK != 0:
        return
    ps = [p for p in ckpt_paths() if is_sched(int(Path(p).stem.split("_")[1]))][-3:]   # last 3 scheduled saves
    sd = [torch.load(p, map_location="cpu", weights_only=False)["model"] for p in ps]
    avg = {k: (sum(s[k].float() for s in sd) / len(sd)).to(sd[0][k].dtype) for k in sd[0]}
    torch.save(m.state_dict(), out / "weights.pt"); torch.save(avg, out / "weights_avg3.pt")
    (out / "spec.json").write_text(json.dumps(spec)); (out / "vocab.json").write_text(json.dumps(vocab, ensure_ascii=False))
    (out / "avg3_sources.json").write_text(json.dumps([Path(p).name for p in ps]))
    logf.write(json.dumps({"event": "final", "step": step, "avg3_of": [Path(p).name for p in ps]}) + "\n"); logf.flush()


# ---------------------------------------------------------------- resume
stream = J.MixStream(A.data_root, A.weights or os.path.join(A.aux, "weights.json"), A.aux, vocab, A.seed, RANK, A.buffer, overlay_dir=A.overlay)
start = 0
logf = open(out / "log.jsonl", "a") if RANK == 0 else None
if A.resume and ckpt_paths():
    blob = torch.load(ckpt_paths()[-1], map_location="cpu", weights_only=False)
    assert blob["world"] == WORLD, "exact resume needs the same world size"
    m.load_state_dict(blob["model"])
    for o, s in zip(opts, blob["opts"]):
        o.load_state_dict(s)
    rs = blob["ranks"][RANK]
    stream.load_state(rs["data"]); random.setstate(rs["py"]); np.random.set_state(rs["np"]); torch.set_rng_state(rs["torch"])
    if rs["cuda"] is not None and dev.type == "cuda":
        torch.cuda.set_rng_state(rs["cuda"], dev)
    start = blob["step"]
    if RANK == 0:
        logf.write(json.dumps({"event": "resume", "step": start}) + "\n"); logf.flush()
    del blob
if RANK == 0:
    logf.write(json.dumps({"event": "start", "step": start, "world": WORLD, "params": NPARAM, "spec": spec, "overlay_sha256sums": J.overlay_digest(A.overlay),
                           "args": vars(A), "gpu": torch.cuda.get_device_name(dev) if dev.type == "cuda" else "cpu"}) + "\n")
    logf.flush()

prod = Producer(stream, A.rows_per_rank); prod.start()
t_start = time.time(); step = start; last_state = None
if dev.type == "cuda":
    torch.cuda.reset_peak_memory_stats(dev)
acc = {"t": 0.0, "sup": 0, "tok": 0, "pad": 0, "flops": 0.0, "n": 0, "loss": 0.0, "mbs": 0, "bh": 0}
_INJECT_NAN = int(os.environ.get("PE_TEST_INJECT_NAN_STEP", "-1"))
gn_max_t = torch.zeros((), device=dev)      # max pre-clip grad norm since this process started (eval telemetry)
gnorm_last = gnorm_max = None
tw = time.time()
while step < A.steps:
    exs, last_state = prod.q.get()
    step += 1
    lrf = set_lr(step)
    if A.arch == "rln_inj":
        m.r_now = r_for_step(step)
    apps = m.block_apps()
    mbs = micro_batches(exs, A.mb_token_apps // apps if A.mb_token_apps else A.mb_tokens)
    bts = [batchify(mb) for mb in mbs]
    cnt = torch.tensor([float(sum(int((t != -100).sum()) for _, t in bts))], device=dev)
    dist.all_reduce(cnt)
    nglob = float(cnt)
    for o in opts:
        o.zero_grad(set_to_none=True)
    lsum = torch.zeros((), device=dev)
    for i, (ids, tgt) in enumerate(bts):
        ctx = ddp.no_sync() if i < len(bts) - 1 else torch.enable_grad()
        with ctx:
            with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                lg = ddp(ids)
            l = F.cross_entropy(lg.float().view(-1, NV), tgt.view(-1), ignore_index=-100, reduction="sum")
            (l * (WORLD / nglob)).backward()      # DDP averages over ranks: x WORLD restores the global sum / nglob
        lsum += l.detach()
    gn = torch.nn.utils.clip_grad_norm_(m.parameters(), A.clip)
    if _INJECT_NAN == step:                       # test hook only (PE_TEST_INJECT_NAN_STEP); never set in production
        gn = gn * float("nan")
    if not math.isfinite(float(gn)):              # per-step guard BEFORE the optimizer step: gn is the global norm of the
        if RANK == 0:                             # all-reduced gradients, identical on every rank, so all ranks stop here
            logf.write(json.dumps({"event": "STOP_NONFINITE", "step": step, "where": "pre_optimizer",
                                   "grad_norm": float(gn), "loss_local": float(lsum)}) + "\n"); logf.flush()
        dist.barrier(); sys.exit(3)               # weights and optimizer state untouched; last checkpoint stays clean
    gn_max_t = torch.maximum(gn_max_t, gn.detach().float())
    for o in opts:
        o.step()
    # accounting
    sup = sum(len(s) - p for s, p in exs); tok = sum(len(s) for s, _ in exs)
    pad = sum(ids.numel() for ids, _ in bts) - tok
    fl = sum(3 * fwd_flops_per_token(len(s), apps) * len(s) for s, _ in exs)
    bh = zlib.crc32(b"".join(s_.tobytes() for s_, _ in exs))
    acc["bh"] = (acc.get("bh") or 0) * 1000003 + bh
    acc["sup"] += sup; acc["tok"] += tok; acc["pad"] += pad; acc["flops"] += fl; acc["n"] += 1
    acc["loss"] += float(lsum); acc["mbs"] += len(bts)
    if step % A.log_every == 0 or step == A.steps:
        if dev.type == "cuda":
            torch.cuda.synchronize(dev)
        dt = time.time() - tw
        agg = torch.tensor([acc["sup"], acc["tok"], acc["pad"], acc["flops"], acc["loss"],
                            torch.cuda.max_memory_allocated(dev) / 2**30 if dev.type == "cuda" else 0.0], device=dev, dtype=torch.float64)
        mx = agg[5].clone(); dist.all_reduce(agg); dist.all_reduce(mx, op=dist.ReduceOp.MAX)
        bhs = [None] * WORLD; dist.all_gather_object(bhs, acc.get("bh", 0) % (2 ** 61))
        nonfinite = not math.isfinite(float(lsum)) or not math.isfinite(float(gn))
        if RANK == 0:
            rec = {"step": step, "loss_char": float(lsum) * WORLD / nglob, "lr_f": round(lrf, 5), "gnorm": float(gn),
                   "r": getattr(m, "r_now", None), "ms_step": 1000 * dt / acc["n"],
                   "sup_chars_s": float(agg[0]) / dt, "tok_s": float(agg[1]) / dt, "pad_frac": float(agg[2]) / max(1.0, float(agg[1] + agg[2])),
                   "mfu": float(agg[3]) / dt / (WORLD * A.peak_tflops * 1e12), "peak_gib": float(mx),
                   "mbs_per_step": acc["mbs"] / acc["n"], "k_batch": float(agg[1]) / max(1.0, float(agg[0])),
                   "elapsed_s": round(time.time() - t_start, 1), "batch_hash": [int(x) for x in bhs]}
            logf.write(json.dumps(rec) + "\n"); logf.flush()
        if nonfinite:
            if RANK == 0:
                logf.write(json.dumps({"event": "STOP_NONFINITE", "step": step}) + "\n"); logf.flush()
            dist.barrier(); sys.exit(3)
        acc = {k: 0 for k in acc}; acc["t"] = 0.0; acc["flops"] = 0.0; acc["loss"] = 0.0
        tw = time.time()
    if A.eval_every and (step % A.eval_every == 0 or step == A.steps):
        nll = dev_nll()
        try:
            tel = telemetry()
        except Exception as e:                  # telemetry must never kill a run
            m.train(); tel = {"telemetry_error": repr(e)[:200]}
        gnorm_last, gnorm_max = float(gn), float(gn_max_t)
        if RANK == 0:
            logf.write(json.dumps({"event": "eval", "step": step, "dev_nll_char_tactic": nll, "grad_norm": gnorm_last,
                                   "grad_norm_max": gnorm_max, **tel}) + "\n"); logf.flush()
        tw = time.time()
    stop_now = (A.stop_after and step - start >= A.stop_after) or (A.max_minutes and (time.time() - t_start) / 60 > A.max_minutes)
    flag = torch.tensor([1.0 if stop_now else 0.0], device=dev); dist.all_reduce(flag, op=dist.ReduceOp.MAX)
    if step % A.save_every == 0 or step == A.steps or float(flag) > 0:
        save(step, last_state)
        tw = time.time()
    if float(flag) > 0 and step < A.steps:
        if RANK == 0:
            logf.write(json.dumps({"event": "stop_for_resume", "step": step}) + "\n"); logf.flush()
        prod.stop = True
        dist.destroy_process_group(); os._exit(0)
if not A.no_final:
    finalize(step)
dist.barrier()
if RANK == 0:
    logf.write(json.dumps({"event": "done", "step": step}) + "\n"); logf.flush()
prod.stop = True
dist.destroy_process_group()
os._exit(0)
