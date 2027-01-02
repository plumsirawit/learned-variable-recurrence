#!/usr/bin/env python3
"""Stage 2 Track 2A-2: 21.3M R-LN (`m1_b1_muon_s1`) Transfer Check for I3-Local (K=8).

Tests whether per-step multimodal local-mixture conditioning transfers to a real 21.3M ATOM-trained
recurrent prover (`m1_b1_muon_s1`: d=640, h=10, ffn=2816, pre=1, core=2, coda=1, r=3, loop_ln=True,
goal_max=1200):

  - `RLN-Plain`:   Matched plain fine-tune of `m1_b1_muon_s1` (K=1) on `P1-Train` (`1,000` steps,
                   `trajs_per_step=16`, AdamW `lr=3e-5`, 100 warmup, cosine to 10%, best `P1-Dev` ckpt),
                   evaluated single-frontier on `S2-Test` at `T=1.0` and `T=1.2`.
  - `RLN-LocalK8`: Identical `m1_b1_muon_s1` backbone + lightweight `K=8` local-mixture adapter
                   (`StateEncoder(d=256)` + `prior_head(256->8)` + `code_emb(8, 640)`, only ~0.8%
                   extra parameters, `std=0.02` init), trained with exact per-code local logsumexp
                   backward (`lr=3e-5` backbone / `3e-4` adapter, identical `P1-Train` stream, 1,000
                   steps, best `P1-Dev` ckpt), evaluated single-frontier on `S2-Test` under `learned`,
                   `uniform`, and `locked1` modes.

Both arms are evaluated across `2` seeds (`s11, s22` = `1,024` paired trials) on fresh disjoint
`S2-Test` (`512` cold-verified `>= 4`-action families) at BOTH equal `T_wall = 20.0 s` and equal
`B = 32` Lean calls under Lean `4.37.0-rc2` + driver v2 (`body_sha=e7ca8fc10b8d3295`).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
import zlib
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import train_tacgen as tg  # noqa: E402

from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    has_forbidden_tactic,
    verify_driver_v2_file,
)
from programme_i.persistence import EOS, PAD, SEP, UNK, StateEncoder, local_trajectory_log_prob
from programme_i.policy_sampler import DEFAULT_CKPT_DIR, _strip_compiled_prefix
from programme_i.stage1_p1_train import STATE_ENC_MAX, TAC_MAX, _enc_text
from programme_i.stage2_track2a1 import sample_next_token_top_p
from programme_i.stats import paired_family_bootstrap_ci


def tacgen_forward_with_cond(
    backbone: tg.TacGen,
    ids: torch.Tensor,
    cond: Optional[torch.Tensor] = None,
    keep: Optional[torch.Tensor] = None,
) -> torch.Tensor:
    """Exact TacGen forward pass with optional per-sequence residual conditioning `cond` (B, d)."""
    x = backbone.emb(ids)
    if cond is not None:
        x = x + cond.unsqueeze(1)
    mask = None
    T = ids.shape[1]
    if keep is not None or backbone.struct is not None:
        cau = torch.ones(T, T, dtype=torch.bool, device=ids.device).tril()[None]
        if keep is not None:
            cau = cau & keep[:, None, :]
        if backbone.struct is not None:
            cau = cau & backbone.struct_mask(ids)
        mask = (cau | torch.eye(T, dtype=torch.bool, device=ids.device)[None])[:, None]
    if backbone.loop and backbone.loop.get("ln"):
        a, nb = backbone.loop["pre"], backbone.loop["core"]
        bl = list(backbone.blocks)
        r = backbone.r_eval  # deterministic pinned depth for exact per-code EM backward!
        for b in bl[:a]:
            x = b(x, backbone.rope, mask=mask) if mask is not None else b(x, backbone.rope)
        for _ in range(r):
            for b in bl[a : a + nb]:
                x = b(x, backbone.rope, mask=mask) if mask is not None else b(x, backbone.rope)
            x = backbone.loop_ln(x)
        for b in bl[a + nb :]:
            x = b(x, backbone.rope, mask=mask) if mask is not None else b(x, backbone.rope)
    else:
        for b in backbone.block_seq():
            x = b(x, backbone.rope, mask=mask) if mask is not None else b(x, backbone.rope)
    return backbone.head(backbone.ln(x))


def tacgen_tactic_log_prob(
    backbone: tg.TacGen,
    ids: torch.Tensor,
    targets: torch.Tensor,
    cond: Optional[torch.Tensor] = None,
    keep: Optional[torch.Tensor] = None,
) -> torch.Tensor:
    logits = tacgen_forward_with_cond(backbone, ids, cond=cond, keep=keep)
    token_nll = F.cross_entropy(
        logits.float().transpose(1, 2), targets, ignore_index=-100, reduction="none"
    )
    valid = targets != -100
    token_lp = torch.where(valid, -token_nll, torch.zeros_like(token_nll))
    return token_lp.sum(dim=-1)


class RLNLocalMixturePolicy(nn.Module):
    """Wraps a TacGen R-LN backbone with a lightweight K=8 local-mixture adapter (~0.8% extra params)."""

    def __init__(self, backbone: tg.TacGen, nv: int, d: int, num_codes: int = 8, enc_d: int = 256):
        super().__init__()
        self.backbone = backbone
        self.d = d
        self.num_codes = num_codes
        self.enc_d = enc_d
        self.root_encoder = StateEncoder(nv, d=enc_d)
        self.prior_head = nn.Linear(enc_d, num_codes)
        self.code_emb = nn.Embedding(num_codes, d)
        nn.init.normal_(self.code_emb.weight, std=0.02)
        nn.init.normal_(self.prior_head.weight, std=0.02)
        nn.init.zeros_(self.prior_head.bias)

    def adapter_parameters(self) -> List[nn.Parameter]:
        return list(self.root_encoder.parameters()) + list(self.prior_head.parameters()) + list(self.code_emb.parameters())

    def root_log_prior(self, root_ids: torch.Tensor) -> torch.Tensor:
        h0 = self.root_encoder(root_ids)
        return F.log_softmax(self.prior_head(h0).float(), dim=-1)


def load_parent_rln(parent_ckpt: Path) -> Tuple[tg.TacGen, Dict[str, int], Dict[str, Any]]:
    meta = json.loads((parent_ckpt / "result.json").read_text(encoding="utf-8"))
    spec = meta["spec"]
    vocab: Dict[str, int] = json.loads((parent_ckpt / "vocab.json").read_text(encoding="utf-8"))
    nv = len(vocab) + 4
    goal_max = int(spec.get("goal_max", 1200))
    tg.GOAL_MAX = max(tg.GOAL_MAX, goal_max)
    backbone = tg.model_from_spec(spec, nv, vocab)
    raw_sd = torch.load(parent_ckpt / "weights.pt", map_location="cpu", weights_only=False)
    if isinstance(raw_sd, dict) and "model" in raw_sd and isinstance(raw_sd["model"], dict):
        raw_sd = raw_sd["model"]
    backbone.load_state_dict(_strip_compiled_prefix(raw_sd))
    if getattr(backbone, "loop", None):
        backbone.r_now = backbone.r_eval
    return backbone, vocab, spec


def _encode_rln_step(state_text: str, tactic: str, vocab: Dict[str, int], goal_max: int) -> Tuple[List[int], int]:
    g = [vocab.get(ch, UNK) for ch in state_text[-goal_max:]]
    t = [vocab.get(ch, UNK) for ch in tactic[:TAC_MAX]] + [EOS]
    return g + [SEP] + t, len(g) + 1


def _pack_rln_batch(
    trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    goal_max: int,
    dev: torch.device,
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    B = len(trajs)
    T = max(len(tr["transitions"]) for tr in trajs)
    roots = [_enc_text(tr["root_state"], vocab, STATE_ENC_MAX, from_end=True) for tr in trajs]
    Lr = max(len(x) for x in roots)
    root_ids = torch.full((B, Lr), PAD, dtype=torch.long)
    for b, r in enumerate(roots):
        root_ids[b, : len(r)] = torch.tensor(r, dtype=torch.long)

    enc_steps = []
    for tr in trajs:
        enc_steps.append([_encode_rln_step(st["s_t"], st["a_t"], vocab, goal_max) for st in tr["transitions"]])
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
    return root_ids.to(dev), step_ids.to(dev), step_tgt.to(dev), step_mask.to(dev), step_keep.to(dev)


def rln_local_chunk_backward_exact(
    model: RLNLocalMixturePolicy,
    root_ids: torch.Tensor,
    step_ids: torch.Tensor,
    step_tgt: torch.Tensor,
    step_mask: torch.Tensor,
    step_keep: torch.Tensor,
    ntot: int,
    use_amp: bool,
) -> float:
    """Exact per-code chain-rule backward pass for RLNLocalMixturePolicy (local K=8 logsumexp NLL)."""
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

    with torch.no_grad():
        log_w_det = model.root_log_prior(root_ids).float()
        step_lp_list = []
        for z in range(K):
            cond = model.code_emb.weight[z].unsqueeze(0).expand(N_valid, model.d)
            with torch.autocast(step_ids.device.type, dtype=torch.bfloat16, enabled=use_amp):
                lp_z = tacgen_tactic_log_prob(model.backbone, valid_ids, valid_tgt, cond=cond, keep=valid_keep).float()
            step_lp_list.append(lp_z)
        step_lp_flat = torch.stack(step_lp_list, dim=-1)
        step_lp = torch.zeros(B, T, K, dtype=torch.float32, device=step_ids.device)
        step_lp[step_mask] = step_lp_flat

        traj_lp = local_trajectory_log_prob(log_w_det, step_lp, step_mask=step_mask)
        resp_btz = F.softmax(log_w_det.unsqueeze(1) + step_lp, dim=-1)
        resp_btz = torch.where(step_mask.unsqueeze(-1), resp_btz, torch.zeros_like(resp_btz))
        prior_weights = resp_btz.sum(dim=1)
        resp_valid = resp_btz[step_mask]
        nll_val = float((-traj_lp.sum() / denom).item())

    if not math.isfinite(nll_val):
        raise RuntimeError(f"Non-finite NLL: {nll_val}")

    with torch.autocast(step_ids.device.type, dtype=torch.bfloat16, enabled=use_amp):
        log_w = model.root_log_prior(root_ids)
    prior_loss = -(prior_weights * log_w.float()).sum() / denom
    prior_loss.backward()

    for z in range(K):
        wz = resp_valid[:, z]
        if float(wz.max().item()) == 0.0:
            continue
        cond = model.code_emb.weight[z].unsqueeze(0).expand(N_valid, model.d)
        with torch.autocast(step_ids.device.type, dtype=torch.bfloat16, enabled=use_amp):
            lp_z = tacgen_tactic_log_prob(model.backbone, valid_ids, valid_tgt, cond=cond, keep=valid_keep)
        dec_loss = -(wz * lp_z.float()).sum() / denom
        dec_loss.backward()

    return nll_val


@torch.no_grad()
def _eval_rln_dev(
    arm: str,
    model: nn.Module,
    dev_trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    goal_max: int,
    dev: torch.device,
) -> Dict[str, float]:
    model.eval()
    tot_nll = 0.0
    tot_chars = 0
    ent_sum = 0.0
    n_roots = 0
    argmax_counts: Counter = Counter()
    code_jsd_sum = 0.0
    n_jsd = 0

    for i in range(0, len(dev_trajs), 4):
        ch = dev_trajs[i : i + 4]
        rids, sids, stgt, smask, skeep = _pack_rln_batch(ch, vocab, goal_max, dev)
        v_ids = sids[smask]
        v_tgt = stgt[smask]
        v_keep = skeep[smask]
        ml = int(v_keep.sum(dim=1).max().item())
        v_ids, v_tgt, v_keep = v_ids[:, :ml], v_tgt[:, :ml], v_keep[:, :ml]
        n_c = int((v_tgt != -100).sum().item())
        tot_chars += n_c

        if arm == "RLN-Plain":
            with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                lp = tacgen_tactic_log_prob(model, v_ids, v_tgt, cond=None, keep=v_keep)  # type: ignore[arg-type]
            tot_nll += float((-lp.float().sum()).item())
        else:
            assert isinstance(model, RLNLocalMixturePolicy)
            B, T, _ = sids.shape
            K = model.num_codes
            log_w = model.root_log_prior(rids).float()
            lp_list = []
            for z in range(K):
                cond = model.code_emb.weight[z].unsqueeze(0).expand(v_ids.shape[0], model.d)
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    lp_list.append(tacgen_tactic_log_prob(model.backbone, v_ids, v_tgt, cond=cond, keep=v_keep).float())
            step_lp = torch.zeros(B, T, K, dtype=torch.float32, device=dev)
            step_lp[smask] = torch.stack(lp_list, dim=-1)
            traj_lp = local_trajectory_log_prob(log_w, step_lp, step_mask=smask)
            tot_nll += float((-traj_lp.sum()).item())
            probs = log_w.exp().detach().cpu().double()
            ent_sum += float(-(probs * log_w.detach().cpu().double()).sum().item())
            n_roots += len(ch)
            for idx in probs.argmax(dim=-1).tolist():
                argmax_counts[idx] += 1
            if n_jsd < 32:
                sub_ids, sub_keep = v_ids[:4], v_keep[:4]
                sep_pos = (sub_ids == SEP).float().argmax(dim=1)
                dists = []
                for z in range(K):
                    cond = model.code_emb.weight[z].unsqueeze(0).expand(sub_ids.shape[0], model.d)
                    with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                        lg = tacgen_forward_with_cond(model.backbone, sub_ids, cond=cond, keep=sub_keep)
                    at_sep = lg[torch.arange(sub_ids.shape[0], device=dev), sep_pos].float()
                    dists.append(F.softmax(at_sep, dim=-1))
                st_d = torch.stack(dists, dim=0)
                md = st_d.mean(dim=0).clamp(min=1e-9)
                kl = (st_d * (st_d.clamp(min=1e-9).log() - md.log())).sum(dim=-1).mean(dim=0)
                code_jsd_sum += float(kl.sum().item())
                n_jsd += int(kl.numel())

    model.train()
    out = {"dev_nll": round(tot_nll / max(1, tot_chars), 4)}
    if arm == "RLN-LocalK8":
        out["prior_entropy"] = round(ent_sum / max(1, n_roots), 4)
        out["active_argmax_codes"] = len(argmax_counts)
        out["code_jsd_nats"] = round(code_jsd_sum / max(1, n_jsd), 4)
    return out


def train_rln_arm(
    arm: str,
    seed: int,
    parent_ckpt: Path,
    train_trajs: List[Dict[str, Any]],
    dev_trajs: List[Dict[str, Any]],
    out_dir: Path,
    steps: int = 1000,
    trajs_per_step: int = 16,
    lr_backbone: float = 3e-5,
    lr_adapter: float = 3e-4,
    warmup: int = 100,
    eval_every: int = 200,
    device: str = "cuda",
) -> Dict[str, Any]:
    t0 = time.time()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    if device == "cuda":
        torch.cuda.manual_seed_all(seed)

    dev = torch.device(device)
    backbone, vocab, spec = load_parent_rln(parent_ckpt)
    goal_max = int(spec.get("goal_max", 1200))
    nv = len(vocab) + 4
    d = int(spec["d"])

    if arm == "RLN-LocalK8":
        model: nn.Module = RLNLocalMixturePolicy(backbone, nv=nv, d=d, num_codes=8, enc_d=256).to(dev).train()
        opt = torch.optim.AdamW(
            [
                {"params": list(model.backbone.parameters()), "lr": lr_backbone},
                {"params": model.adapter_parameters(), "lr": lr_adapter},
            ],
            betas=(0.9, 0.95),
            weight_decay=0.01,
        )
    else:
        model = backbone.to(dev).train()
        opt = torch.optim.AdamW(model.parameters(), lr=lr_backbone, betas=(0.9, 0.95), weight_decay=0.01)

    n_params = sum(p.numel() for p in model.parameters())
    order: List[int] = []

    def _next_trajs(k_tr: int) -> List[Dict[str, Any]]:
        nonlocal order
        res = []
        while len(res) < k_tr:
            if not order:
                order = list(range(len(train_trajs)))
                rng.shuffle(order)
            res.append(train_trajs[order.pop()])
        return res

    out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(out_dir, 0o700)
    (out_dir / "vocab.json").write_text(json.dumps(vocab), encoding="utf-8")

    d0 = _eval_rln_dev(arm, model, dev_trajs, vocab, goal_max, dev)
    best_dev = d0["dev_nll"]
    torch.save(model.state_dict(), out_dir / "best_weights.pt")
    hist = [{"step": 0, "train_nll": None, **d0, "s": round(time.time() - t0, 1)}]
    print(f"[{arm} s{seed}] step=0/{steps} dev={d0['dev_nll']:.4f}", flush=True)

    n_mb = 8
    mb_sz = trajs_per_step // n_mb
    total_sup_chars = 0
    max_gn = 0.0

    for st in range(1, steps + 1):
        if st <= warmup:
            mult = st / warmup
        else:
            prog = (st - warmup) / max(1, steps - warmup)
            mult = 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog))
        opt.param_groups[0]["lr"] = lr_backbone * mult
        if len(opt.param_groups) > 1:
            opt.param_groups[1]["lr"] = lr_adapter * mult

        batch = _next_trajs(trajs_per_step)
        chunks = [_pack_rln_batch(batch[i * mb_sz : (i + 1) * mb_sz], vocab, goal_max, dev) for i in range(n_mb)]
        ntot = sum(int(((c[2] != -100) & c[3].unsqueeze(-1)).sum().item()) for c in chunks)
        total_sup_chars += ntot

        opt.zero_grad(set_to_none=True)
        loss_val = 0.0
        for rids, sids, stgt, smask, skeep in chunks:
            if arm == "RLN-LocalK8":
                loss_val += rln_local_chunk_backward_exact(
                    model, rids, sids, stgt, smask, skeep, ntot, use_amp=(dev.type == "cuda")  # type: ignore[arg-type]
                )
            else:
                v_ids, v_tgt, v_keep = sids[smask], stgt[smask], skeep[smask]
                ml = int(v_keep.sum(dim=1).max().item())
                v_ids, v_tgt, v_keep = v_ids[:, :ml], v_tgt[:, :ml], v_keep[:, :ml]
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    lp = tacgen_tactic_log_prob(model, v_ids, v_tgt, cond=None, keep=v_keep)  # type: ignore[arg-type]
                    loss = -lp.float().sum() / float(max(1, ntot))
                if not torch.isfinite(loss):
                    raise RuntimeError(f"Non-finite loss at step {st} arm={arm} seed={seed}")
                loss.backward()
                loss_val += float(loss.detach().item())

        gn = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item())
        if not math.isfinite(gn):
            raise RuntimeError(f"Non-finite grad_norm at step {st} arm={arm} seed={seed}")
        max_gn = max(max_gn, gn)
        opt.step()

        if st % eval_every == 0 or st == steps:
            dstat = _eval_rln_dev(arm, model, dev_trajs, vocab, goal_max, dev)
            rec = {"step": st, "train_nll": round(loss_val, 4), **dstat, "s": round(time.time() - t0, 1)}
            hist.append(rec)
            extra = (
                f" H={dstat['prior_entropy']:.3f} jsd={dstat['code_jsd_nats']:.4f}"
                if "prior_entropy" in dstat
                else ""
            )
            print(f"[{arm} s{seed}] step={st}/{steps} train={loss_val:.4f} dev={dstat['dev_nll']:.4f}{extra} ({rec['s']}s)", flush=True)
            if dstat["dev_nll"] < best_dev:
                best_dev = dstat["dev_nll"]
                torch.save(model.state_dict(), out_dir / "best_weights.pt")

    torch.save(model.state_dict(), out_dir / "weights.pt")
    meta = {
        "arm": arm,
        "seed": seed,
        "parent_ckpt": str(parent_ckpt),
        "spec": spec,
        "n_params": n_params,
        "num_codes": 8 if arm == "RLN-LocalK8" else 1,
        "enc_d": 256 if arm == "RLN-LocalK8" else 0,
        "steps": steps,
        "trajs_per_step": trajs_per_step,
        "total_sup_chars": total_sup_chars,
        "best_dev_nll": round(best_dev, 4),
        "final_diag": hist[-1],
        "max_grad_norm": round(max_gn, 4),
        "train_s": round(time.time() - t0, 2),
        "history": hist,
    }
    (out_dir / "result.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


class RLNPolicyRunner:
    """Single-frontier inference wrapper for RLN-Plain and RLN-LocalK8."""

    def __init__(self, ckpt_dir: Path, device: str = "cuda", use_best: bool = True):
        self.ckpt_dir = Path(ckpt_dir)
        self.meta = json.loads((self.ckpt_dir / "result.json").read_text(encoding="utf-8"))
        self.arm: str = self.meta["arm"]
        self.spec = self.meta["spec"]
        self.vocab: Dict[str, int] = json.loads((self.ckpt_dir / "vocab.json").read_text(encoding="utf-8"))
        self.inv = {int(i): ch for ch, i in self.vocab.items()}
        self.goal_max = int(self.spec.get("goal_max", 1200))
        nv = len(self.vocab) + 4
        tg.GOAL_MAX = max(tg.GOAL_MAX, self.goal_max)
        backbone = tg.model_from_spec(self.spec, nv, self.vocab)
        self.dev = torch.device(device)
        if self.arm == "RLN-LocalK8":
            self.model: nn.Module = RLNLocalMixturePolicy(
                backbone, nv=nv, d=int(self.spec["d"]), num_codes=int(self.meta["num_codes"]), enc_d=int(self.meta["enc_d"])
            )
            self.backbone = self.model.backbone
        else:
            self.model = backbone
            self.backbone = backbone
        wfile = self.ckpt_dir / ("best_weights.pt" if (use_best and (self.ckpt_dir / "best_weights.pt").is_file()) else "weights.pt")
        self.model.load_state_dict(torch.load(wfile, map_location="cpu", weights_only=False))
        self.model.to(self.dev).eval()
        for p in self.model.parameters():
            p.requires_grad_(False)

    @torch.no_grad()
    def prior_probs(self, root_state: str, mode: str = "learned") -> torch.Tensor:
        assert isinstance(self.model, RLNLocalMixturePolicy)
        r_ids = torch.tensor([_enc_text(root_state, self.vocab, STATE_ENC_MAX, from_end=True)], dtype=torch.long, device=self.dev)
        return self.model.root_log_prior(r_ids).exp().squeeze(0).cpu()

    @torch.no_grad()
    def sample(
        self,
        state_text: str,
        k: int = 8,
        temp: float = 1.0,
        top_p: float = 1.0,
        sample_seed: int = 7331,
        file: str = "",
        decl: str = "",
    ) -> List[Tuple[str, float]]:
        return self._sample_impl(state_text, codes=None, k=k, temp=temp, top_p=top_p, sample_seed=sample_seed, file=file, decl=decl)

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
        return self._sample_impl(state_text, codes=codes, k=len(codes), temp=temp, top_p=1.0, sample_seed=sample_seed, file=file, decl=decl)

    def _sample_impl(
        self,
        state_text: str,
        codes: Optional[List[int]],
        k: int,
        temp: float,
        top_p: float,
        sample_seed: int,
        file: str,
        decl: str,
    ) -> List[Tuple[str, float]]:
        sd = zlib.crc32(f"{sample_seed}|{file}|{decl}".encode("utf-8"))
        torch.manual_seed(sd)
        if self.dev.type == "cuda":
            torch.cuda.manual_seed_all(sd)
        g = state_text[-self.goal_max :] if len(state_text) > self.goal_max else state_text
        prompt = [self.vocab.get(ch, UNK) for ch in g] + [SEP]
        ids = torch.tensor([prompt] * k, dtype=torch.long, device=self.dev)
        cond = None
        if codes is not None:
            assert isinstance(self.model, RLNLocalMixturePolicy)
            cond = self.model.code_emb(torch.tensor(codes, dtype=torch.long, device=self.dev))

        lp = torch.zeros(k, dtype=torch.float32, device=self.dev)
        done = torch.zeros(k, dtype=torch.bool, device=self.dev)
        outs: List[torch.Tensor] = []
        use_amp = self.dev.type == "cuda"
        for _ in range(TAC_MAX):
            with torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=use_amp):
                logits = tacgen_forward_with_cond(self.backbone, ids, cond=cond)[:, -1].float()
            nxt, logp = sample_next_token_top_p(logits, temp=temp, top_p=top_p, greedy_row0=True)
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


def analyze_track2a2(eval_dir: Path, seeds: List[int], agg_out: Path) -> None:
    arms = ["RLN-Plain_T1.0", "RLN-Plain_T1.2", "RLN-LocalK8_learned", "RLN-LocalK8_uniform", "RLN-LocalK8_locked1"]
    maps: Dict[Tuple[str, int], Dict[str, Dict[str, Any]]] = {}
    for arm in arms:
        for sd in seeds:
            p = eval_dir / f"{arm}_s{sd}.jsonl"
            if p.is_file():
                maps[(arm, sd)] = {json.loads(l)["root_id"]: json.loads(l) for l in p.open("r", encoding="utf-8") if l.strip()}

    summary: Dict[str, Any] = {}
    for arm in arms:
        rows = []
        per_seed = {}
        for sd in seeds:
            if (arm, sd) in maps:
                s_rows = list(maps[(arm, sd)].values())
                rows.extend(s_rows)
                sc = [r for r in s_rows if not r.get("infra_fault")]
                per_seed[f"s{sd}"] = {
                    "clean": len(sc),
                    "b32_pct": round(100.0 * sum(1 for r in sc if r.get("cold_verified_at_b32")) / max(1, len(sc)), 2),
                    "wall_pct": round(100.0 * sum(1 for r in sc if r.get("cold_verified_at_wall")) / max(1, len(sc)), 2),
                }
        if not rows:
            continue
        cl = [r for r in rows if not r.get("infra_fault")]
        n = len(cl)
        vw = sum(1 for r in cl if r.get("cold_verified_at_wall"))
        vb = sum(1 for r in cl if r.get("cold_verified_at_b32"))
        summary[arm] = {
            "clean": n,
            "infra": len(rows) - n,
            "ver_b32": vb,
            "ver_b32_pct": round(100.0 * vb / max(1, n), 3),
            "ver_wall": vw,
            "ver_wall_pct": round(100.0 * vw / max(1, n), 3),
            "mean_calls": round(sum(r.get("lean_calls", 0) for r in cl) / max(1, n), 2),
            "mean_unique_cands": round(sum(r.get("mean_unique_cands", 0.0) for r in cl) / max(1, n), 3),
            "mean_policy_s": round(sum(r.get("policy_s", 0.0) for r in cl) / max(1, n), 3),
            "mean_lean_s": round(sum(r.get("lean_s", 0.0) for r in cl) / max(1, n), 3),
            "per_seed": per_seed,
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

    defs = [
        ("RLN-LocalK8_learned_vs_RLN-Plain_T1.0", "RLN-LocalK8_learned", "RLN-Plain_T1.0"),
        ("RLN-LocalK8_learned_vs_RLN-Plain_T1.2", "RLN-LocalK8_learned", "RLN-Plain_T1.2"),
        ("RLN-LocalK8_uniform_vs_RLN-Plain_T1.0", "RLN-LocalK8_uniform", "RLN-Plain_T1.0"),
        ("RLN-LocalK8_uniform_vs_RLN-Plain_T1.2", "RLN-LocalK8_uniform", "RLN-Plain_T1.2"),
        ("RLN-LocalK8_learned_vs_locked1", "RLN-LocalK8_learned", "RLN-LocalK8_locked1"),
        ("RLN-LocalK8_learned_vs_uniform", "RLN-LocalK8_learned", "RLN-LocalK8_uniform"),
    ]
    b32_c = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_b32")) for k, a, b in defs if a in summary and b in summary}
    wall_c = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_wall")) for k, a, b in defs if a in summary and b in summary}
    out = {"arms": summary, "b32_contrasts": b32_c, "wall_contrasts": wall_c}
    agg_out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


def main() -> None:
    from programme_i.stage2_track2a1 import eval_one_single_frontier

    ap = argparse.ArgumentParser(description="Stage 2 Track 2A-2 Runner (21.3M R-LN Transfer Check)")
    ap.add_argument("--mode", choices=["train", "eval", "analyze"], required=True)
    ap.add_argument("--parent-ckpt", type=Path, default=DEFAULT_CKPT_DIR)
    ap.add_argument("--p1-data-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1"))
    ap.add_argument("--test-panel", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/data/s2_test_512.jsonl"))
    ap.add_argument("--ckpt-root", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/ckpts"))
    ap.add_argument("--ckpt-dir", type=Path)
    ap.add_argument("--is-i3", action="store_true")
    ap.add_argument("--i3-mode", choices=["learned", "uniform", "locked1"], default="learned")
    ap.add_argument("--temp", type=float, default=1.0)
    ap.add_argument("--top-p", type=float, default=1.0)
    ap.add_argument("--arms", default="RLN-Plain,RLN-LocalK8")
    ap.add_argument("--seeds", default="11,22")
    ap.add_argument("--steps", type=int, default=1000)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--wall-s", type=float, default=20.0)
    ap.add_argument("--max-calls", type=int, default=128)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--seed", type=int, default=7331)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--items-out", type=Path)
    ap.add_argument("--eval-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/runs/track2a2_eval"))
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/runs/track2a2_agg.json"))
    args = ap.parse_args()

    if args.mode == "train":
        train_trajs = [json.loads(l) for l in (args.p1_data_dir / "p1_train.jsonl").open("r", encoding="utf-8") if l.strip()]
        dev_trajs = [json.loads(l) for l in (args.p1_data_dir / "p1_dev_256.jsonl").open("r", encoding="utf-8") if l.strip()]
        arms = [a.strip() for a in args.arms.split(",") if a.strip()]
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        recs = []
        for arm in arms:
            for sd in seeds:
                out_dir = args.ckpt_root / f"{arm}_s{sd}"
                if (out_dir / "best_weights.pt").is_file() and (out_dir / "result.json").is_file():
                    print(f"[{arm} s{sd}] already trained, skipping", flush=True)
                    recs.append(json.loads((out_dir / "result.json").read_text(encoding="utf-8")))
                else:
                    recs.append(train_rln_arm(arm, sd, args.parent_ckpt, train_trajs, dev_trajs, out_dir, steps=args.steps))
        args.agg_out.parent.mkdir(parents=True, exist_ok=True)
        args.agg_out.write_text(json.dumps({"runs": recs}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"runs": recs}, indent=2))
        return

    if args.mode == "analyze":
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        analyze_track2a2(args.eval_dir, seeds, args.agg_out)
        return

    verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    all_items = [json.loads(l) for l in args.test_panel.open("r", encoding="utf-8") if l.strip()]
    pol = RLNPolicyRunner(args.ckpt_dir, device="cuda")

    args.items_out.parent.mkdir(parents=True, exist_ok=True)
    done_ids: set[str] = set()
    if args.resume and args.items_out.is_file():
        for line in args.items_out.open("r", encoding="utf-8"):
            if line.strip():
                done_ids.add(json.loads(line)["root_id"])

    mode = "a" if (args.resume and args.items_out.is_file()) else "w"
    with args.items_out.open(mode, encoding="utf-8") as fout:
        for idx, it in enumerate(all_items):
            if idx % sh_n != sh_i or it["root_id"] in done_ids:
                continue
            rec = eval_one_single_frontier(
                it, pol, args.is_i3, args.i3_mode,  # type: ignore[arg-type]
                args.temp, args.top_p,
                args.driver_body, args.lean_repo, args.toolchain_bin,
                wall_budget_s=args.wall_s, max_lean_calls_cap=args.max_calls, k=args.k, seed=args.seed,
            )
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()
    os.chmod(args.items_out, 0o600)


if __name__ == "__main__":
    main()
