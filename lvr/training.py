"""Training engine: objectives, FLOP-budgeted LR schedule, checkpoint/resume, cooperative
resource checks.  One process = one chunk of one run; returns a status:
  done | chunk_end | stop | pause | yield (profile now requires a different nice / GPU disallowed)
"""
from __future__ import annotations

import json
import math
import os
import random
import signal
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from . import bench
from . import data as D
from .models import GateI, GateII, GateIII, Untied, build, fwd_flops
from .resources import ROOT, current_caps, sentinel

RUNS = ROOT / "runs"
CKPT_EVERY_UPDATES = 500
CKPT_EVERY_S = 600
CHECK_EVERY_S = 60
MIN_FREE_GIB = 0.3      # absolute floor of device free memory
GROWTH_YIELD_GIB = 0.75  # yield if free memory drops this much below our settled level
MEM_CHECK_S = 15


# ---------------- data stream ----------------
class Sampler:
    """Deterministic stratified stream: every batch of 128 has 32 examples per task.
    Order depends only on (data_seed, task, epoch) so runs see identical data."""

    def __init__(self, pool: dict, device, per_task: int = 32, seed: int = bench.DATA_SEED):
        # compact on-device storage (uint8 tokens, int16 labels); converted per batch
        self.pool = {t: (torch.as_tensor(a["tokens"], device=device),
                         torch.as_tensor(a["labels"], device=device),
                         torch.as_tensor(a["difficulty"], device=device))
                     for t, a in pool.items()}
        self.n = {t: len(a["tokens"]) for t, a in pool.items()}
        self.per_task, self.seed, self.cursor = per_task, seed, 0
        self._perm = {}

    def perm(self, t, epoch):
        key = (t, epoch)
        if key not in self._perm:
            self._perm = {k: v for k, v in self._perm.items() if k[1] >= epoch - 1}
            g = np.random.default_rng([self.seed, t, epoch])
            self._perm[key] = torch.as_tensor(g.permutation(self.n[t]))
        return self._perm[key]

    def next(self):
        xs, ys, ts = [], [], []
        for t in sorted(self.pool):
            idx = []
            c = self.cursor
            while len(idx) < self.per_task:
                ep, off = divmod(c, self.n[t])
                take = min(self.per_task - len(idx), self.n[t] - off)
                idx.append(self.perm(t, ep)[off:off + take]); c += take
                if sum(len(i) for i in idx) >= self.per_task:
                    break
            idx = torch.cat(idx).to(self.pool[t][0].device)
            tok, lab, _ = self.pool[t]
            xs.append(tok[idx].long()); ys.append(lab[idx].long()); ts.append(torch.full((len(idx),), t, device=idx.device))
        self.cursor += self.per_task
        x, y, tk = torch.cat(xs), torch.cat(ys), torch.cat(ts)
        # interleave so every microbatch of 32 has 8 examples per task
        nt = len(self.pool)
        order = torch.arange(len(x), device=x.device).view(nt, -1).t().reshape(-1)
        return x[order], y[order], tk[order]


# ---------------- losses / metrics ----------------
def per_example_ce(logits, labels):
    ce = F.cross_entropy(logits.float().transpose(1, 2), labels, ignore_index=D.IGNORE, reduction="none")
    valid = labels != D.IGNORE
    return (ce * valid).sum(1) / valid.sum(1)


def exact_match(logits, labels):
    valid = labels != D.IGNORE
    return ((logits.argmax(-1) == labels) | ~valid).all(1)


def kd_loss(logits, t_logits, labels, tau=2.0):
    valid = labels != D.IGNORE
    lp = F.log_softmax(logits.float() / tau, -1)
    tp = F.log_softmax(t_logits.float() / tau, -1)
    kl = (tp.exp() * (tp - lp)).sum(-1)
    return tau * tau * (kl * valid).sum(1) / valid.sum(1)


def norm_cost(model, sched: torch.Tensor) -> torch.Tensor:
    """Logical core compute normalized to the model's maximum (chosen once: core block evals)."""
    if isinstance(model, GateI):
        return sched[:, 0].float() / model.node_K[0]
    return sched.sum(1).float() / sum(model.node_K)


# ---------------- run state ----------------
def lr_at(frac: float, peak: float, warm: float = 0.03, floor: float = 0.1) -> float:
    if frac < warm:
        return peak * max(frac, 1e-4) / warm
    p = min(1.0, (frac - warm) / (1 - warm))
    return peak * (floor + (1 - floor) * 0.5 * (1 + math.cos(math.pi * p)))


def anneal(frac, start, end, v0):
    if end <= start:
        return 0.0
    return v0 * max(0.0, 1 - (frac - start) / (end - start))


def atomic_save(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    torch.save(obj, tmp)
    os.replace(tmp, path)


class Run:
    def __init__(self, cfg: dict, device="cuda"):
        self.cfg, self.device = cfg, device
        self.dir = RUNS / cfg["run_id"]
        self.ckdir = self.dir / "checkpoints"
        self.dir.mkdir(parents=True, exist_ok=True)
        seed = cfg["seed"]
        torch.manual_seed(seed); random.seed(seed); np.random.seed(seed)
        self.model = build(cfg["model"]).to(device)
        self.teacher = None
        decay = [p for n, p in self.model.named_parameters() if p.dim() >= 2]
        nodecay = [p for n, p in self.model.named_parameters() if p.dim() < 2]
        self.opt = torch.optim.AdamW([{"params": decay, "weight_decay": 0.01},
                                      {"params": nodecay, "weight_decay": 0.0}],
                                     lr=cfg["lr"], betas=(0.9, 0.95))
        self.state = {"updates": 0, "flops": 0.0, "phys_flops": 0.0, "examples": 0, "stage": 0,
                      "active_s": 0.0, "baseline": {}, "milestones_done": [], "best_dev": -1.0,
                      "bad_checks": 0, "last_eval_frac": -1.0}
        self.rng = random.Random(seed * 7919 + 1)
        pool = bench.load("train", verify=False)
        if cfg.get("pool_limit"):           # overfit/smoke tests only
            pool = {t: {k: v[:cfg["pool_limit"]] for k, v in a.items()} for t, a in pool.items()}
        self.sampler = Sampler(pool, device)
        if not self.load(self.ckdir / "latest.pt"):
            if cfg.get("parent"):
                self.load(Path(cfg["parent"]), from_parent=True)
            (self.dir / "config.json").write_text(json.dumps(cfg, indent=1))

    # ---- checkpointing ----
    def payload(self):
        return {"model": self.model.state_dict(), "opt": self.opt.state_dict(), "state": self.state,
                "cursor": self.sampler.cursor, "py_rng": self.rng.getstate(),
                "torch_rng": torch.get_rng_state(), "cuda_rng": torch.cuda.get_rng_state_all(),
                "np_rng": np.random.get_state(), "cfg": self.cfg}

    def save(self, name="latest.pt"):
        atomic_save(self.payload(), self.ckdir / name)

    def load(self, path: Path, from_parent=False) -> bool:
        if not path.exists():
            return False
        ck = torch.load(path, map_location=self.device, weights_only=False)
        self.model.load_state_dict(ck["model"])
        self.sampler.cursor = ck["cursor"]
        if from_parent:   # warm start: keep data cursor, flops, updates, optimizer moments
            self.opt.load_state_dict(ck["opt"])
            for k in ("updates", "flops", "phys_flops", "examples", "active_s", "baseline"):
                self.state[k] = ck["state"][k]
            self.state["parent_flops"] = ck["state"]["flops"]
            return True
        self.opt.load_state_dict(ck["opt"])
        self.state = ck["state"]
        self.rng.setstate(ck["py_rng"])
        torch.set_rng_state(ck["torch_rng"].cpu())
        torch.cuda.set_rng_state_all([s.cpu() for s in ck["cuda_rng"]])
        np.random.set_state(ck["np_rng"])
        return True

    def log(self, rec: dict):
        with open(self.dir / "metrics.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")

    # ---- objectives: each returns (loss, logical_fwd_flops, physical_fwd_flops, train_mult) ----
    def set_trainable(self, head_only: bool):
        for n, p in self.model.named_parameters():
            p.requires_grad_(n.startswith("H.") if head_only else True)

    def obj_ce(self, x, y, tk):
        m = self.model
        out = m(x)
        loss = per_example_ce(out, y)
        if self.teacher is not None:
            with torch.no_grad():
                t = self.teacher(x)
            eta = self.cfg.get("kd_eta", 0.5)
            loss = (1 - eta) * loss + eta * kd_loss(out, t, y)
        f = fwd_flops(m) * len(x)
        return loss.mean(), f, f, 3.0

    def obj_fixed(self, x, y, tk):
        """Sampled legal schedule per microbatch (uniform per node); hard recurrence."""
        m = self.model
        fs = self.cfg.get("fixed_sched")         # prespecified fixed schedule (optional control)
        sched = torch.tensor([fs if fs else [self.rng.randint(1, K) for K in m.node_K]],
                             device=x.device).expand(len(x), -1)
        out = m.run_schedule(x, sched)
        loss = per_example_ce(out, y)
        if self.teacher is not None:
            with torch.no_grad():
                t = self.teacher(x)
            eta = self.cfg.get("kd_eta", 0.5)
            loss = (1 - eta) * loss + eta * kd_loss(out, t, y)
        f = float(fwd_flops(m, sched).sum())
        return loss.mean(), f, f, 3.0

    def obj_g1_exact(self, x, y, tk, head_only: bool, frac, st):
        """Gate I exact expected categorical objective over k=1..K."""
        m, K = self.model, self.model.node_K[0]
        lam, mu = self.cfg.get("lam", 0.1), (0.0 if head_only else self.cfg.get("mu", 0.2))
        gamma = anneal(frac, st["from"], st["until"], self.cfg.get("gamma", 0.01))
        traj, hl = m.trajectory_logits(x, K)                       # [B,K,8,C], [B,K]
        B = len(x)
        ell = torch.stack([per_example_ce(traj[:, k], y) for k in range(K)], 1)   # [B,K]
        if self.teacher is not None:
            with torch.no_grad():
                t = self.teacher(x)
            eta = self.cfg.get("kd_eta", 0.5)
            ell = (1 - eta) * ell + eta * torch.stack([kd_loss(traj[:, k], t, y) for k in range(K)], 1)
        if head_only:
            ell = ell.detach()
        c = torch.arange(1, K + 1, device=x.device).float() / K
        logp = F.log_softmax(hl.float() / self.cfg.get("head_temp", 1.0), -1)
        p = logp.exp()
        J = (p * (ell + lam * c)).sum(1) + mu * ell.mean(1) + gamma * (p * logp).sum(1)
        # cost: E + all K applications + K decodes + head (all executed)
        f = self._g1_exact_flops(B)
        mult = 1.0 + 2.0 * self._head_flops(B) / f if head_only else 3.0
        return J.mean(), f, f, mult

    def _g1_exact_flops(self, B):
        from .models import block_macs
        m, K = self.model, self.model.node_K[0]
        blk = block_macs(D.SEQ_LEN, m.d, m.ffn)
        dec = blk + D.N_QUERY * m.d * D.NUM_CLASSES
        head = 2 * m.d * (m.d // 2) + (m.d // 2) * K
        return 2.0 * B * (blk + K * len(m.R.blocks) * blk + K * dec + head)

    def _head_flops(self, B):
        """Forward FLOPs of all heads (frozen-backbone training: backward only through heads)."""
        m = self.model
        return 2.0 * B * sum(2 * m.d * (m.d // 2) + (m.d // 2) * K for K in m.node_K)

    def obj_pg(self, x, y, tk, head_only: bool, frac, st):
        """Score-function policy gradient with per-task EMA baseline (Gates I/II/III)."""
        m = self.model
        lam = self.cfg.get("lam", 0.1)
        gamma = anneal(frac, st["from"], st["until"], self.cfg.get("gamma", 0.01))
        logps, ents = [], []

        def policy(i, logits):
            dist = torch.distributions.Categorical(logits=logits.float())
            k = dist.sample()
            logps.append(dist.log_prob(k)); ents.append(dist.entropy())
            return k + 1

        if self.cfg.get("aux_random", 0) and self.rng.random() < self.cfg["aux_random"] and not head_only:
            return self.obj_fixed(x, y, tk)
        out, sched, _ = m.head_logits_and_run(x, policy)
        ell = per_example_ce(out, y)
        if self.teacher is not None:
            with torch.no_grad():
                t = self.teacher(x)
            eta = self.cfg.get("kd_eta", 0.5)
            ell = (1 - eta) * ell + eta * kd_loss(out, t, y)
        cost = norm_cost(m, sched)
        Js = (ell.detach() + lam * cost)
        b = torch.zeros_like(Js)
        for t in tk.unique().tolist():
            key = str(t)
            sel = tk == t
            b[sel] = self.state["baseline"].get(key, float(Js[sel].mean()))
        adv = (Js - b).detach()
        slp, sent = torch.stack(logps, 1).sum(1), torch.stack(ents, 1).sum(1)
        loss = adv * slp - gamma * sent
        if not head_only:
            loss = loss + ell
        for t in tk.unique().tolist():          # update baseline after use (independent of action)
            key = str(t)
            v = float(Js[tk == t].mean())
            old = self.state["baseline"].get(key, v)
            self.state["baseline"][key] = 0.95 * old + 0.05 * v
        f = float(fwd_flops(m, sched).sum())
        mult = 1.0 + 2.0 * self._head_flops(len(x)) / f if head_only else 3.0
        self._last_sched = sched
        return loss.mean(), f, f, mult

    # ---- main loop ----
    def stage_at(self, frac):
        for i, st in enumerate(self.cfg["stages"]):
            if frac < st["until"] - 1e-12:
                return i, st
        return None, None

    def step(self, frac, st):
        obj = st["objective"]
        head_only = obj.endswith("_head")
        self.set_trainable(head_only)
        self.model.train()
        mb = self.cfg.get("microbatch", 32)
        x, y, tk = self.sampler.next()
        lr = lr_at(frac, self.cfg["lr"]) if not st.get("const_lr") else st["const_lr"]
        for g in self.opt.param_groups:
            g["lr"] = lr
        self.opt.zero_grad(set_to_none=True)
        tot_f = tot_p = tot_loss = 0.0
        nmb = len(x) // mb
        for i in range(nmb):
            sl = slice(i * mb, (i + 1) * mb)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=self.device == "cuda"):
                if obj == "ce":
                    loss, f, p, mult = self.obj_ce(x[sl], y[sl], tk[sl])
                elif obj == "fixed":
                    loss, f, p, mult = self.obj_fixed(x[sl], y[sl], tk[sl])
                elif obj.startswith("g1exact"):
                    loss, f, p, mult = self.obj_g1_exact(x[sl], y[sl], tk[sl], head_only, frac, st)
                elif obj.startswith("pg"):
                    loss, f, p, mult = self.obj_pg(x[sl], y[sl], tk[sl], head_only, frac, st)
                else:
                    raise ValueError(obj)
            (loss / nmb).backward()
            tot_f += f * mult; tot_p += p * mult; tot_loss += float(loss.detach()) / nmb
        gn = torch.nn.utils.clip_grad_norm_([p for p in self.model.parameters() if p.requires_grad], 1.0)
        if not torch.isfinite(gn):
            self.opt.zero_grad(set_to_none=True)
            self.state["nonfinite"] = self.state.get("nonfinite", 0) + 1
        else:
            self.opt.step()
        if self.teacher is not None:   # teacher forward cost on student side is pipeline cost
            self.state["teacher_flops"] = self.state.get("teacher_flops", 0.0) + fwd_flops(self.teacher) * len(x)
        self.state["updates"] += 1
        self.state["examples"] += len(x)
        self.state["flops"] += tot_f
        self.state["phys_flops"] += tot_p
        return tot_loss, float(gn), lr

    def run_chunk(self, max_seconds: float, eval_fn=None) -> str:
        cfg, B = self.cfg, self.cfg["budget_flops"]
        caps = current_caps()
        frac0_nice = os.nice(0)
        if self.device == "cuda":
            total = torch.cuda.get_device_properties(0).total_memory
            torch.cuda.set_per_process_memory_fraction(min(0.95, caps.vram_gib * 2 ** 30 / total))
        stop = {"sig": False}
        signal.signal(signal.SIGTERM, lambda *_: stop.update(sig=True))
        signal.signal(signal.SIGINT, lambda *_: stop.update(sig=True))
        signal.signal(signal.SIGHUP, lambda *_: stop.update(sig=True))   # tmux pane closed
        t_start = t_check = t_ck = time.time()
        u_ck = u_start = self.state["updates"]
        status = "chunk_end"
        last_t = time.time()
        while True:
            frac = self.state["flops"] / B
            for ms in cfg.get("milestones", []):
                if frac >= ms and ms not in self.state["milestones_done"]:
                    self.save(f"milestone_{ms:.2f}.pt")
                    self.state["milestones_done"].append(ms)
            if eval_fn and frac - self.state["last_eval_frac"] >= cfg.get("eval_every_frac", 0.1):
                self.state["last_eval_frac"] = frac
                if eval_fn(self, frac) == "early_stop":
                    status = "done"; break
            si, st = self.stage_at(frac)
            if st is None or self.state["updates"] >= cfg.get("max_updates", 10 ** 9):
                status = "done"; break
            if st.get("teacher") and self.teacher is None:
                self._load_teacher(st["teacher"])
            loss, gn, lr = self.step(frac, st)
            now = time.time()
            self.state["active_s"] += now - last_t
            last_t = now
            if self.state["updates"] % 25 == 0:
                rec = {"u": self.state["updates"], "ex": self.state["examples"], "flops": self.state["flops"],
                       "frac": frac, "stage": si, "loss": loss, "gn": gn, "lr": lr,
                       "mem_gib": torch.cuda.max_memory_allocated() / 2 ** 30 if self.device == "cuda" else 0}
                if hasattr(self, "_last_sched"):
                    rec["mean_sched"] = self._last_sched.float().mean(0).tolist()
                self.log(rec)
            if not math.isfinite(loss):
                self.state["nonfinite"] = self.state.get("nonfinite", 0) + 1
                if self.state["nonfinite"] > 20:
                    status = "failed_nan"; break
            if self.device == "cuda" and now - getattr(self, "_t_mem", 0) >= MEM_CHECK_S:
                self._t_mem = now
                free = torch.cuda.mem_get_info()[0] / 2 ** 30
                if not hasattr(self, "_steady_free") and self.state["updates"] - u_start >= 20:
                    self._steady_free = free         # our own footprint has settled
                ref = getattr(self, "_steady_free", None)
                if free < MIN_FREE_GIB or (ref is not None and free < ref - GROWTH_YIELD_GIB):
                    status = "yield"; break          # another job is growing: release device memory
            if now - t_check >= CHECK_EVERY_S or stop["sig"]:
                t_check = now
                if stop["sig"] or sentinel("STOP"):
                    status = "stop"; break
                if sentinel("PAUSE"):
                    status = "pause"; break
                c = current_caps()
                if not c.gpu_allowed or c.nice > frac0_nice:
                    status = "yield"; break

            if self.state["updates"] - u_ck >= CKPT_EVERY_UPDATES or now - t_ck >= CKPT_EVERY_S:
                self.save(); t_ck, u_ck = now, self.state["updates"]
            if now - t_start >= max_seconds:
                break
        self.save()
        if status == "done":
            self.save("final.pt")
        return status

    def _load_teacher(self, path):
        ck = torch.load(path, map_location=self.device, weights_only=False)
        self.teacher = build(ck["cfg"]["model"]).to(self.device).eval()
        self.teacher.load_state_dict(ck["model"])
        for p in self.teacher.parameters():
            p.requires_grad_(False)
