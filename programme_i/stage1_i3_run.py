#!/usr/bin/env python3
"""Stage 1 Conditional Extension I3: Discrete Strategy Persistence (Local vs Persistent, K=8).

Implements the exact preregistered I3 comparison on the identical P1-Train / P1-Dev / P1-Test splits:
  - Training (`--mode train`):
      * I3-Local:      exact log P_local(tau)      = sum_t logsumexp_z (log w_z + log p_{t,z})
      * I3-Persistent: exact log P_persistent(tau) = logsumexp_z (log w_z + sum_t log p_{t,z})
      Identical DiscreteStrategyMixturePolicy (d=256, L=4, h=8, ffn=1024, K=8), identical data stream,
      optimizer (AdamW lr=3e-4, 300 warmup, cosine to 3e-5, 3,000 steps), and character-weighted NLL.
      Also logs code occupancy, prior entropy, and conditional tactic-logit divergence across codes.
  - Evaluation (`--mode eval`):
      Equal total active search wall time (`T_wall = 20.0 s` divided across 2 attempts of `10.0 s`
      with separate frontiers — NO free attempts per code, coupled RNG stream):
      * 2x2 objective x inference cross: {I3-Local, I3-Persistent} x {redraw, retain}
      * Prior interventions on I3-Persistent+retain: `uniform` and `permuted` across matched roots
      * Matched-restart control on `P1-Plain` (`2 x 10.0 s`)
  - Analysis (`--mode analyze`):
      Paired percentage-point differences, exact two-sided McNemar p, and 10,000-replicate
      family-clustered bootstrap 95% CIs on `P1-Test` >= 4-action primary multistep stratum.
"""
from __future__ import annotations

import argparse
import heapq
import itertools
import json
import math
import os
import random
import tempfile
import time
import zlib
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

import torch
import torch.nn.functional as F

from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    has_forbidden_tactic,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.explicit_history import format_control_input
from programme_i.persistence import (
    EOS,
    PAD,
    SEP,
    UNK,
    DiscreteStrategyMixturePolicy,
    PriorMode,
    apply_prior_mode,
    local_trajectory_log_prob,
    persistent_trajectory_log_prob,
)
from programme_i.run_pillar2_reversals import _reach_path
from programme_i.stage1_p1_eval import P1PolicyRunner
from programme_i.stage1_p1_train import GOAL_MAX, STATE_ENC_MAX, TAC_MAX, _enc_text, _encode_step_seq
from programme_i.stats import holm_bonferroni, paired_family_bootstrap_ci

ObjectiveType = Literal["local", "persistent"]
SearchRule = Literal["retain", "redraw"]


def _pack_i3_batch(trajs: List[Dict[str, Any]], vocab: Dict[str, int], dev: torch.device):
    B = len(trajs)
    T = max(len(tr["transitions"]) for tr in trajs)
    roots = [_enc_text(tr["root_state"], vocab, STATE_ENC_MAX, from_end=True) for tr in trajs]
    Lr = max(len(x) for x in roots)
    root_ids = torch.full((B, Lr), PAD, dtype=torch.long)
    for b, r in enumerate(roots):
        root_ids[b, : len(r)] = torch.tensor(r, dtype=torch.long)

    enc_steps = []
    for tr in trajs:
        st_l = []
        for step in tr["transitions"]:
            prompt = format_control_input(tr["root_state"], step["s_t"], (), mode="state_only", goal_max=GOAL_MAX)
            st_l.append(_encode_step_seq(prompt, step["a_t"], vocab))
        enc_steps.append(st_l)
    L = max(len(seq) for tr in enc_steps for seq, _ in tr)
    step_ids = torch.full((B, T, L), PAD, dtype=torch.long)
    step_tgt = torch.full((B, T, L), -100, dtype=torch.long)
    step_keep = torch.zeros((B, T, L), dtype=torch.bool)
    step_mask = torch.zeros((B, T), dtype=torch.bool)
    for b, tr in enumerate(enc_steps):
        for t, (seq, p) in enumerate(tr):
            step_ids[b, t, : len(seq)] = torch.tensor(seq, dtype=torch.long)
            step_tgt[b, t, p - 1 : len(seq) - 1] = torch.tensor(seq[p:], dtype=torch.long)
            step_keep[b, t, : len(seq)] = True
            step_mask[b, t] = True
    return (
        root_ids.to(dev),
        step_ids.to(dev),
        step_tgt.to(dev),
        step_mask.to(dev),
        step_keep.to(dev),
    )


def _i3_chunk_backward_exact(
    model: DiscreteStrategyMixturePolicy,
    root_ids: torch.Tensor,
    step_ids: torch.Tensor,
    step_tgt: torch.Tensor,
    step_mask: torch.Tensor,
    step_keep: torch.Tensor,
    objective: ObjectiveType,
    ntot: int,
    use_amp: bool,
) -> float:
    """Memory-efficient EXACT backward pass for local / persistent K=8 log-sum-exp NLL.

    By the chain rule for logsumexp:
      d/d(theta) [-log P(tau)] = -sum_{t,z} r_{t,z} d/d(theta) log p_{t,z}
      d/d(phi)   [-log P(tau)] = -sum_{z}   R_z     d/d(phi)   log w_z
    where r_{t,z} are the exact detached posterior responsibilities. Running backward one code z
    at a time reduces peak activation VRAM by ~8x while remaining mathematically identical to
    backpropagating through the joint K-code graph.
    """
    B, T, _ = step_ids.shape
    K = model.num_codes
    valid_ids = step_ids[step_mask]
    valid_tgt = step_tgt[step_mask]
    valid_keep = step_keep[step_mask]
    max_len = int(valid_keep.sum(dim=1).max().item())
    valid_ids = valid_ids[:, :max_len]
    valid_tgt = valid_tgt[:, :max_len]
    valid_keep = valid_keep[:, :max_len]
    N_valid = valid_ids.shape[0]
    denom = float(max(1, ntot))

    # 1. Exact no-grad pass to compute step_lp (B, T, K) and posterior responsibilities
    with torch.no_grad():
        log_w_det = model.root_log_prior(root_ids, mode="learned").float()  # (B, K)
        step_lp_list = []
        for z in range(K):
            cond = model.code_emb.weight[z].unsqueeze(0).expand(N_valid, model.d)
            with torch.autocast(step_ids.device.type, dtype=torch.bfloat16, enabled=use_amp):
                lp_z = model.decoder.tactic_log_prob(valid_ids, valid_tgt, cond=cond, keep=valid_keep).float()
            step_lp_list.append(lp_z)
        step_lp_flat = torch.stack(step_lp_list, dim=-1)  # (N_valid, K)
        step_lp = torch.zeros(B, T, K, dtype=torch.float32, device=step_ids.device)
        step_lp[step_mask] = step_lp_flat

        if objective == "local":
            traj_lp = local_trajectory_log_prob(log_w_det, step_lp, step_mask=step_mask)
            # r_{b,t,z} = softmax_z(log_w[b,z] + step_lp[b,t,z]) on valid steps
            resp_btz = F.softmax(log_w_det.unsqueeze(1) + step_lp, dim=-1)
            resp_btz = torch.where(step_mask.unsqueeze(-1), resp_btz, torch.zeros_like(resp_btz))
            prior_weights = resp_btz.sum(dim=1)  # (B, K)
        else:
            traj_lp = persistent_trajectory_log_prob(log_w_det, step_lp, step_mask=step_mask)
            traj_per_code = torch.where(step_mask.unsqueeze(-1), step_lp, torch.zeros_like(step_lp)).sum(dim=1)
            resp_bz = F.softmax(log_w_det + traj_per_code, dim=-1)  # (B, K)
            resp_btz = resp_bz.unsqueeze(1).expand(B, T, K)
            resp_btz = torch.where(step_mask.unsqueeze(-1), resp_btz, torch.zeros_like(resp_btz))
            prior_weights = resp_bz  # (B, K)

        resp_valid = resp_btz[step_mask]  # (N_valid, K)
        nll_val = float((-traj_lp.sum() / denom).item())

    if not math.isfinite(nll_val):
        raise RuntimeError(f"Non-finite NLL: {nll_val}")

    # 2. Exact prior gradient (root_encoder + prior_head)
    with torch.autocast(step_ids.device.type, dtype=torch.bfloat16, enabled=use_amp):
        log_w = model.root_log_prior(root_ids, mode="learned")
    prior_loss = -(prior_weights * log_w.float()).sum() / denom
    prior_loss.backward()

    # 3. Exact decoder + code_emb gradient, one code z at a time (~8x less VRAM!)
    for z in range(K):
        wz = resp_valid[:, z]
        if float(wz.max().item()) == 0.0:
            continue
        cond = model.code_emb.weight[z].unsqueeze(0).expand(N_valid, model.d)
        with torch.autocast(step_ids.device.type, dtype=torch.bfloat16, enabled=use_amp):
            lp_z = model.decoder.tactic_log_prob(valid_ids, valid_tgt, cond=cond, keep=valid_keep)
        dec_loss = -(wz * lp_z.float()).sum() / denom
        dec_loss.backward()

    return nll_val


def _i3_chunk_nll_sum(
    model: DiscreteStrategyMixturePolicy,
    root_ids: torch.Tensor,
    step_ids: torch.Tensor,
    step_tgt: torch.Tensor,
    step_mask: torch.Tensor,
    step_keep: torch.Tensor,
    objective: ObjectiveType,
) -> Tuple[torch.Tensor, int, torch.Tensor]:
    """Compact valid-step evaluation of exact K=8 local/persistent trajectory NLL."""
    B, T, L = step_ids.shape
    K = model.num_codes
    log_w = model.root_log_prior(root_ids, mode="learned")  # (B, K)

    valid_ids = step_ids[step_mask]
    valid_tgt = step_tgt[step_mask]
    valid_keep = step_keep[step_mask]
    max_len = int(valid_keep.sum(dim=1).max().item())
    valid_ids = valid_ids[:, :max_len]
    valid_tgt = valid_tgt[:, :max_len]
    valid_keep = valid_keep[:, :max_len]
    N_valid = valid_ids.shape[0]

    step_lp_valid = []
    for z in range(K):
        cond = model.code_emb.weight[z].unsqueeze(0).expand(N_valid, model.d)
        lp_z = model.decoder.tactic_log_prob(valid_ids, valid_tgt, cond=cond, keep=valid_keep)
        step_lp_valid.append(lp_z)
    step_lp_flat = torch.stack(step_lp_valid, dim=-1)  # (N_valid, K)
    step_lp = torch.zeros(B, T, K, dtype=step_lp_flat.dtype, device=step_ids.device)
    step_lp[step_mask] = step_lp_flat

    if objective == "local":
        traj_lp = local_trajectory_log_prob(log_w, step_lp, step_mask=step_mask)
    else:
        traj_lp = persistent_trajectory_log_prob(log_w, step_lp, step_mask=step_mask)
    n_chars = int((valid_tgt != -100).sum().item())
    return -traj_lp.sum(), n_chars, log_w


@torch.no_grad()
def _eval_i3_dev(
    model: DiscreteStrategyMixturePolicy,
    dev_trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    objective: ObjectiveType,
    dev: torch.device,
) -> Dict[str, float]:
    model.eval()
    tot_nll = 0.0
    tot_chars = 0
    prior_probs_sum = torch.zeros(model.num_codes, dtype=torch.float64)
    ent_sum = 0.0
    n_roots = 0
    argmax_counts: Counter = Counter()
    code_jsd_sum = 0.0
    n_jsd = 0

    for i in range(0, len(dev_trajs), 8):
        ch = dev_trajs[i : i + 8]
        rids, sids, stgt, smask, skeep = _pack_i3_batch(ch, vocab, dev)
        with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
            nll_s, nc, log_w = _i3_chunk_nll_sum(model, rids, sids, stgt, smask, skeep, objective)
        tot_nll += float(nll_s.item())
        tot_chars += nc
        probs = log_w.exp().detach().cpu().double()
        prior_probs_sum += probs.sum(dim=0)
        ent_sum += float(-(probs * log_w.detach().cpu().double()).sum().item())
        n_roots += len(ch)
        for idx in probs.argmax(dim=-1).tolist():
            argmax_counts[idx] += 1

        # Measure conditional output divergence across codes at fixed states (Concern #2 diagnostic)
        if n_jsd < 32:
            v_ids = sids[smask][:8]
            v_keep = skeep[smask][:8]
            ml = int(v_keep.sum(dim=1).max().item())
            v_ids, v_keep = v_ids[:, :ml], v_keep[:, :ml]
            # Evaluate next-token dist at SEP position across all K codes
            sep_pos = (v_ids == SEP).float().argmax(dim=1)
            code_dists = []
            for z in range(model.num_codes):
                cond = model.code_emb.weight[z].unsqueeze(0).expand(v_ids.shape[0], model.d)
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    lg = model.decoder(v_ids, cond=cond, keep=v_keep)
                at_sep = lg[torch.arange(v_ids.shape[0], device=dev), sep_pos].float()
                code_dists.append(F.softmax(at_sep, dim=-1))
            stacked = torch.stack(code_dists, dim=0)  # (K, M, V)
            mean_d = stacked.mean(dim=0).clamp(min=1e-9)
            kl = (stacked * (stacked.clamp(min=1e-9).log() - mean_d.log())).sum(dim=-1).mean(dim=0)
            code_jsd_sum += float(kl.sum().item())
            n_jsd += int(kl.numel())

    model.train()
    occ = (prior_probs_sum / max(1, n_roots)).tolist()
    return {
        "dev_nll": round(tot_nll / max(1, tot_chars), 4),
        "prior_entropy": round(ent_sum / max(1, n_roots), 4),
        "active_argmax_codes": len(argmax_counts),
        "max_code_prob": round(max(occ), 4),
        "min_code_prob": round(min(occ), 4),
        "code_jsd_nats": round(code_jsd_sum / max(1, n_jsd), 4),
    }


def train_i3(
    objective: ObjectiveType,
    seed: int,
    train_trajs: List[Dict[str, Any]],
    dev_trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    out_dir: Path,
    steps: int = 3000,
    trajs_per_step: int = 16,
    lr_peak: float = 3e-4,
    warmup: int = 300,
    eval_every: int = 300,
    device: str = "cuda",
) -> Dict[str, Any]:
    t0 = time.time()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    if device == "cuda":
        torch.cuda.manual_seed_all(seed)

    dev = torch.device(device)
    nv = len(vocab) + 4
    d, n_layers, n_heads, ffn, maxlen, num_codes = 256, 4, 8, 1024, GOAL_MAX + TAC_MAX + 4, 8
    model = DiscreteStrategyMixturePolicy(
        nv, num_codes=num_codes, d=d, n_layers=n_layers, n_heads=n_heads, ffn=ffn, maxlen=maxlen
    ).to(dev).train()
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=lr_peak, betas=(0.9, 0.95), weight_decay=0.01)

    order: List[int] = []

    def _next_trajs(k: int) -> List[Dict[str, Any]]:
        nonlocal order
        res = []
        while len(res) < k:
            if not order:
                order = list(range(len(train_trajs)))
                rng.shuffle(order)
            res.append(train_trajs[order.pop()])
        return res

    out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(out_dir, 0o700)
    (out_dir / "vocab.json").write_text(json.dumps(vocab), encoding="utf-8")

    best_dev = float("inf")
    total_sup_chars = 0
    max_gn = 0.0
    hist = []
    # Micro-batch into 4 chunks of 4 trajectories so K=8 passes fit comfortably in VRAM
    n_mb = 4
    mb_sz = trajs_per_step // n_mb

    for st in range(1, steps + 1):
        if st <= warmup:
            lr = lr_peak * (st / warmup)
        else:
            prog = (st - warmup) / max(1, steps - warmup)
            lr = lr_peak * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog)))
        for pg in opt.param_groups:
            pg["lr"] = lr

        batch = _next_trajs(trajs_per_step)
        chunks = [_pack_i3_batch(batch[i * mb_sz : (i + 1) * mb_sz], vocab, dev) for i in range(n_mb)]
        ntot = sum(int(((c[2] != -100) & c[3].unsqueeze(-1)).sum().item()) for c in chunks)
        total_sup_chars += ntot

        opt.zero_grad(set_to_none=True)
        loss_val = 0.0
        for rids, sids, stgt, smask, skeep in chunks:
            loss_val += _i3_chunk_backward_exact(
                model, rids, sids, stgt, smask, skeep, objective, ntot, use_amp=(dev.type == "cuda")
            )

        gn = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item())
        if not math.isfinite(gn):
            raise RuntimeError(f"Non-finite grad_norm at step {st} obj={objective} seed={seed}")
        max_gn = max(max_gn, gn)
        opt.step()

        if st % eval_every == 0 or st == steps:
            dstat = _eval_i3_dev(model, dev_trajs, vocab, objective, dev)
            rec = {"step": st, "train_nll": round(loss_val, 4), **dstat, "s": round(time.time() - t0, 1)}
            hist.append(rec)
            print(
                f"[I3-{objective} s{seed}] step={st}/{steps} train={loss_val:.4f} dev={dstat['dev_nll']:.4f} "
                f"H={dstat['prior_entropy']:.3f} jsd={dstat['code_jsd_nats']:.4f} ({rec['s']}s)",
                flush=True,
            )
            if dstat["dev_nll"] < best_dev:
                best_dev = dstat["dev_nll"]
                torch.save(model.state_dict(), out_dir / "best_weights.pt")

    torch.save(model.state_dict(), out_dir / "weights.pt")
    meta = {
        "arm": f"I3-{objective}",
        "objective": objective,
        "seed": seed,
        "n_params": n_params,
        "arch": {"d": d, "n_layers": n_layers, "n_heads": n_heads, "ffn": ffn, "num_codes": num_codes, "maxlen": maxlen},
        "steps": steps,
        "trajs_per_step": trajs_per_step,
        "total_sup_chars": total_sup_chars,
        "best_dev_nll": round(best_dev, 4),
        "final_diag": hist[-1] if hist else {},
        "max_grad_norm": round(max_gn, 4),
        "train_s": round(time.time() - t0, 2),
        "history": hist,
    }
    (out_dir / "result.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


class I3PolicyRunner:
    def __init__(self, ckpt_dir: Path, device: str = "cuda"):
        self.ckpt_dir = Path(ckpt_dir)
        self.meta = json.loads((self.ckpt_dir / "result.json").read_text(encoding="utf-8"))
        self.vocab: Dict[str, int] = json.loads((self.ckpt_dir / "vocab.json").read_text(encoding="utf-8"))
        self.inv = {int(i): ch for ch, i in self.vocab.items()}
        nv = len(self.vocab) + 4
        arch = self.meta["arch"]
        self.dev = torch.device(device)
        self.model = DiscreteStrategyMixturePolicy(
            nv, num_codes=arch["num_codes"], d=arch["d"], n_layers=arch["n_layers"],
            n_heads=arch["n_heads"], ffn=arch["ffn"], maxlen=arch["maxlen"],
        )
        wfile = self.ckpt_dir / ("best_weights.pt" if (self.ckpt_dir / "best_weights.pt").is_file() else "weights.pt")
        self.model.load_state_dict(torch.load(wfile, map_location="cpu", weights_only=False))
        self.model.to(self.dev).eval()
        for p in self.model.parameters():
            p.requires_grad_(False)

    @torch.no_grad()
    def prior_probs(self, root_state: str, mode: PriorMode = "learned") -> torch.Tensor:
        r_ids = torch.tensor([_enc_text(root_state, self.vocab, STATE_ENC_MAX, from_end=True)], dtype=torch.long, device=self.dev)
        lw = self.model.root_log_prior(r_ids, mode="learned" if mode == "permuted" else mode)
        return lw.exp().squeeze(0).cpu()

    @torch.no_grad()
    def sample_with_codes(
        self,
        state_text: str,
        codes: List[int],
        temp: float = 1.0,
        sample_seed: int = 7331,
        file: str = "",
        decl: str = "",
    ) -> List[Tuple[str, float]]:
        k = len(codes)
        sd = zlib.crc32(f"{sample_seed}|{file}|{decl}".encode("utf-8"))
        torch.manual_seed(sd)
        if self.dev.type == "cuda":
            torch.cuda.manual_seed_all(sd)
        g = state_text[-GOAL_MAX:] if len(state_text) > GOAL_MAX else state_text
        prompt = [self.vocab.get(ch, UNK) for ch in g] + [SEP]
        ids = torch.tensor([prompt] * k, dtype=torch.long, device=self.dev)
        code_t = torch.tensor(codes, dtype=torch.long, device=self.dev)
        cond = self.model.code_emb(code_t)

        lp = torch.zeros(k, dtype=torch.float32, device=self.dev)
        done = torch.zeros(k, dtype=torch.bool, device=self.dev)
        outs: List[torch.Tensor] = []
        use_amp = self.dev.type == "cuda"
        for _ in range(TAC_MAX):
            with torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=use_amp):
                logits = self.model.decoder(ids, cond=cond)[:, -1].float()
            logp = torch.log_softmax(logits, dim=-1)
            probs = torch.softmax(logits / temp, dim=-1)
            nxt = torch.multinomial(probs, 1)[:, 0]
            nxt[0] = logp[0].argmax()
            nxt = torch.where(done, torch.full_like(nxt, EOS), nxt)
            lp = lp + torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
            outs.append(nxt)
            done = done | (nxt == EOS)
            ids = torch.cat([ids, nxt[:, None]], dim=1)
            if bool(done.all()):
                break

        res: Dict[str, float] = {}
        for row, score in zip(torch.stack(outs, dim=1).tolist(), lp.tolist()):
            if EOS not in row:
                continue
            body = row[: row.index(EOS)]
            if any(tok in (PAD, SEP, UNK) for tok in body):
                continue
            tac = "".join(self.inv.get(tok, "") for tok in body).strip()
            if not tac or has_forbidden_tactic(tac):
                continue
            if tac not in res or res[tac] < score:
                res[tac] = float(score)
        return sorted(res.items(), key=lambda x: -x[1])


def eval_one_i3_theorem(
    item: Dict[str, Any],
    donor_root: Optional[str],
    pol: Any,
    is_plain_restart: bool,
    search_rule: SearchRule,
    prior_mode: PriorMode,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    total_wall_s: float = 20.0,
    n_attempts: int = 2,
    max_calls_total: int = 128,
    k: int = 8,
    seed: int = 7331,
) -> Dict[str, Any]:
    """Divides one equal total wall-time budget across `n_attempts` separate-frontier attempts."""
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    rid = item["root_id"]
    fid = item["family_id"]
    target_text = item["target_text"]
    other_s = int(item.get("other_sorries", 0))

    with tempfile.TemporaryDirectory(prefix="pi_i3ev_", dir="/tmp/lvr-spongn/programme_i/stage1/runs") as wdir:
        os.chmod(wdir, 0o700)
        cmd_fifo = os.path.join(wdir, "cmd.fifo")
        resp_fifo = os.path.join(wdir, "resp.fifo")
        tfile = os.path.join(wdir, "target.lean")
        errlog = os.path.join(wdir, "stderr.log")
        try:
            info = mktemp_mod.write_temp(tfile, target_text, cmd_fifo, resp_fifo)
        except Exception:
            return {"root_id": rid, "family_id": fid, "n_actions": item["n_actions"], "infra_fault": True, "cold_verified": False}
        other_s = int(info.get("other_sorries_kept", other_s))
        drv = driver_py_mod.Driver(
            str(lean_repo), str(toolchain_bin), tfile, cmd_fifo, resp_fifo, tac_timeout=10.0, stderr_path=errlog
        )
        try:
            drv.start()
            init_goals = drv.initial(timeout=150.0)
            if init_goals is None:
                return {"root_id": rid, "family_id": fid, "n_actions": item["n_actions"], "infra_fault": True, "cold_verified": False}
            root_state = "\n".join(init_goals)

            t_start = time.perf_counter()
            code_rng = torch.Generator()
            code_rng.manual_seed(zlib.crc32(f"code|{seed}|{rid}".encode("utf-8")))

            prior_p = None
            if not is_plain_restart:
                p_root = donor_root if (prior_mode == "permuted" and donor_root) else root_state
                prior_p = pol.prior_probs(p_root, mode=prior_mode)

            per_attempt_s = total_wall_s / n_attempts
            per_attempt_calls = max_calls_total // n_attempts
            total_calls = 0
            found_tactics: Optional[List[str]] = None
            found_at_calls: Optional[int] = None
            found_at_wall: Optional[float] = None
            infra_fault = False

            for att in range(n_attempts):
                if found_tactics is not None or infra_fault:
                    break
                att_deadline = min(t_start + total_wall_s, time.perf_counter() + per_attempt_s)
                att_code = int(torch.multinomial(prior_p, 1, generator=code_rng).item()) if prior_p is not None else 0
                ctr = itertools.count()
                heap: List[Tuple[float, int, List[Tuple[str, str]], str]] = [(0.0, next(ctr), [], root_state)]
                seen = {root_state}
                att_calls = 0
                exp_idx = 0

                while heap and att_calls < per_attempt_calls and time.perf_counter() < att_deadline:
                    neg_sc, _, path, state = heapq.heappop(heap)
                    exp_idx += 1
                    heapq.heappush(heap, (neg_sc + 2.0, next(ctr), path, state))
                    if not _reach_path(drv, root_state, path):
                        infra_fault = True
                        break
                    if is_plain_restart:
                        cands = pol.sample(state, None, k=k, temp=1.0, sample_seed=seed + att * 997, file=rid, decl=f"e{exp_idx}")
                    else:
                        if search_rule == "retain":
                            codes = [att_code] * k
                        else:
                            codes = torch.multinomial(prior_p, k, replacement=True, generator=code_rng).tolist()
                        cands = pol.sample_with_codes(state, codes, temp=1.0, sample_seed=seed + att * 997, file=rid, decl=f"e{exp_idx}")
                    for tac, lp in cands:
                        if att_calls >= per_attempt_calls or time.perf_counter() >= att_deadline:
                            break
                        att_calls += 1
                        total_calls += 1
                        st, goals = drv.tactic(tac)
                        if st is None:
                            infra_fault = True
                            break
                        if st == "C":
                            found_tactics = [t for t, _ in path] + [tac]
                            found_at_calls = total_calls
                            found_at_wall = time.perf_counter() - t_start
                            break
                        if st == "O":
                            nxt = "\n".join(goals)
                            if nxt not in seen:
                                seen.add(nxt)
                                heapq.heappush(heap, (neg_sc - lp, next(ctr), path + [(tac, nxt)], nxt))
                            u_st, _ = drv.undo()
                            if u_st != "O" and not _reach_path(drv, root_state, path):
                                infra_fault = True
                                break
                    if found_tactics is not None or infra_fault:
                        break

            drv.end(timeout=10.0)
            cold_ver = False
            if found_tactics is not None and not infra_fault:
                ts = search_mod.TheoremSearch(None, str(lean_repo), str(toolchain_bin), wdir, "ver")
                ver_ok, _, _, _ = ts._verify(target_text, found_tactics, other_s)
                cold_ver = bool(ver_ok)

            return {
                "root_id": rid,
                "family_id": fid,
                "n_actions": int(item["n_actions"]),
                "infra_fault": infra_fault,
                "cold_verified": cold_ver,
                "cold_verified_at_wall": bool(cold_ver and found_at_wall is not None and found_at_wall <= total_wall_s),
                "cold_verified_at_b32": bool(cold_ver and found_at_calls is not None and found_at_calls <= 32),
                "lean_calls": total_calls,
                "active_wall_s": round(time.perf_counter() - t_start, 4),
            }
        finally:
            drv.close()


def analyze_i3(eval_dir: Path, seeds: List[int], agg_out: Path) -> None:
    cells = [
        "Plain_restart2",
        "Local_redraw",
        "Local_retain",
        "Persistent_redraw",
        "Persistent_retain",
        "Persistent_retain_uniform",
        "Persistent_retain_permuted",
    ]
    maps: Dict[Tuple[str, int], Dict[str, Dict[str, Any]]] = {}
    for c in cells:
        for sd in seeds:
            p = eval_dir / f"{c}_s{sd}.jsonl"
            if p.is_file():
                maps[(c, sd)] = {json.loads(l)["root_id"]: json.loads(l) for l in p.open("r", encoding="utf-8") if l.strip()}

    summary = {}
    for c in cells:
        rows = []
        for sd in seeds:
            if (c, sd) in maps:
                rows.extend(maps[(c, sd)].values())
        if not rows:
            continue
        cl = [r for r in rows if not r.get("infra_fault")]
        n = len(cl)
        vw = sum(1 for r in cl if r.get("cold_verified_at_wall"))
        vb = sum(1 for r in cl if r.get("cold_verified_at_b32"))
        summary[c] = {
            "clean": n,
            "infra": len(rows) - n,
            "ver_wall": vw,
            "ver_wall_pct": round(100.0 * vw / max(1, n), 3),
            "ver_b32": vb,
            "ver_b32_pct": round(100.0 * vb / max(1, n), 3),
            "mean_calls": round(sum(r.get("lean_calls", 0) for r in cl) / max(1, n), 2),
        }

    def _pairs(a: str, b: str, field: str) -> List[Tuple[str, bool, bool]]:
        out = []
        for sd in seeds:
            ma, mb = maps.get((a, sd), {}), maps.get((b, sd), {})
            for rid in sorted(set(ma) & set(mb)):
                ra, rb = ma[rid], mb[rid]
                if ra.get("infra_fault") or rb.get("infra_fault"):
                    continue
                out.append((ra["family_id"], bool(ra.get(field)), bool(rb.get(field))))
        return out

    contrast_defs = [
        ("Persistent_retain_vs_Local_redraw", "Persistent_retain", "Local_redraw"),
        ("Persistent_retain_vs_Plain_restart2", "Persistent_retain", "Plain_restart2"),
        ("Persistent_retain_vs_Persistent_redraw", "Persistent_retain", "Persistent_redraw"),
        ("Local_retain_vs_Local_redraw", "Local_retain", "Local_redraw"),
        ("Persistent_retain_vs_uniform", "Persistent_retain", "Persistent_retain_uniform"),
        ("Persistent_retain_vs_permuted", "Persistent_retain", "Persistent_retain_permuted"),
    ]
    wall_c = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_wall")) for k, a, b in contrast_defs}
    b32_c = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_b32")) for k, a, b in contrast_defs}

    out = {"cells": summary, "wall_contrasts_ge4": wall_c, "b32_contrasts_ge4": b32_c}
    agg_out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 I3 Discrete Strategy Persistence Runner")
    ap.add_argument("--mode", choices=["train", "eval", "analyze"], required=True)
    ap.add_argument("--data-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1"))
    ap.add_argument("--ckpt-root", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/ckpts"))
    ap.add_argument("--ckpt-dir", type=Path)
    ap.add_argument("--plain-restart", action="store_true")
    ap.add_argument("--search-rule", choices=["retain", "redraw"], default="retain")
    ap.add_argument("--prior-mode", choices=["learned", "uniform", "permuted"], default="learned")
    ap.add_argument("--seeds", default="11,22")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--wall-s", type=float, default=20.0)
    ap.add_argument("--n-attempts", type=int, default=2)
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--items-out", type=Path)
    ap.add_argument("--eval-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/i3_eval"))
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/i3_agg.json"))
    args = ap.parse_args()

    if args.mode == "train":
        train_trajs = [json.loads(l) for l in (args.data_dir / "p1_train.jsonl").open("r", encoding="utf-8") if l.strip()]
        dev_trajs = [json.loads(l) for l in (args.data_dir / "p1_dev_256.jsonl").open("r", encoding="utf-8") if l.strip()]
        vocab = json.loads((args.data_dir / "vocab.json").read_text(encoding="utf-8"))
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        recs = []
        for obj in ("local", "persistent"):
            for sd in seeds:
                recs.append(
                    train_i3(
                        objective=obj,  # type: ignore[arg-type]
                        seed=sd,
                        train_trajs=train_trajs,
                        dev_trajs=dev_trajs,
                        vocab=vocab,
                        out_dir=args.ckpt_root / f"I3-{obj}_s{sd}",
                        steps=args.steps,
                    )
                )
        args.agg_out.write_text(json.dumps({"runs": recs}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"runs": recs}, indent=2))
        return

    if args.mode == "analyze":
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        analyze_i3(args.eval_dir, seeds, args.agg_out)
        return

    verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    all_items = [
        json.loads(l)
        for l in (args.data_dir / "p1_test_512.jsonl").open("r", encoding="utf-8")
        if l.strip() and int(json.loads(l)["n_actions"]) >= 4
    ]
    pol: Any = P1PolicyRunner(args.ckpt_dir, device="cuda") if args.plain_restart else I3PolicyRunner(args.ckpt_dir, device="cuda")

    args.items_out.parent.mkdir(parents=True, exist_ok=True)
    with args.items_out.open("w", encoding="utf-8") as fout:
        for idx, it in enumerate(all_items):
            if idx % sh_n != sh_i:
                continue
            donor_root = all_items[(idx + 1) % len(all_items)]["root_state"] if args.prior_mode == "permuted" else None
            rec = eval_one_i3_theorem(
                it, donor_root, pol, args.plain_restart,
                args.search_rule, args.prior_mode,  # type: ignore[arg-type]
                args.driver_body, args.lean_repo, args.toolchain_bin,
                total_wall_s=args.wall_s, n_attempts=args.n_attempts,
            )
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()
    os.chmod(args.items_out, 0o600)


if __name__ == "__main__":
    main()
