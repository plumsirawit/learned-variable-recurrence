#!/usr/bin/env python3
"""Stage 1 Pillar 1 Trainer: ~5M D4 Arms (P1-Plain, P1-Root, P1-History, P1-GRU).

Trains all 4 preregistered ~5M D4 arms (`d=256, L=4, h=8, ffn=1024`, tied emb/head, `goal_max=1200`,
`tac_max=192`) x 2 seeds (`s1=11, s2=22`) on the EXACT same cold-replayed trajectory pool (`P1-Train`),
identical trajectory sampling order per seed, identical supervised tactic+EOS character budget,
AdamW (`lr=3e-4`, 500 warmup, cosine decay to `3e-5`, `wd=0.01`, `clip=1.0`, `bf16` autocast).

Arms:
  - P1-Plain:   ConditionedCharDecoder on current state x_t only (`mode='state_only'`)
  - P1-Root:    ConditionedCharDecoder on root + current state (`mode='root_plus_state'`)
  - P1-History: Mandatory cheap explicit-history control (`mode='explicit_history'`, last 4 accepted steps)
  - P1-GRU:     PersistentMemoryPolicy (same D4 decoder + 128-d GRU CrossStepMemory m_t, NO static z)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Literal, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from programme_i.explicit_history import AcceptedStepRecord, ControlMode, format_control_input
from programme_i.memory import FEEDBACK_DIM, PersistentMemoryPolicy, StepFeedback
from programme_i.persistence import EOS, PAD, SEP, UNK, ConditionedCharDecoder

ArmType = Literal["P1-Plain", "P1-Root", "P1-History", "P1-GRU"]
GOAL_MAX = 1200
TAC_MAX = 192
STATE_ENC_MAX = 512
ACT_ENC_MAX = 128


def build_vocab(trajs: List[Dict[str, Any]], min_count: int = 5) -> Dict[str, int]:
    c: Counter = Counter()
    for tr in trajs:
        c.update(tr["root_state"])
        for st in tr["transitions"]:
            c.update(st["s_t"])
            c.update(st["a_t"])
    # Ensure explicit-history marker tokens are always in vocab
    c.update("[ROOT] [HIST] [STATE] ; g=()+-0123456789,F…\n")
    chars = sorted(ch for ch, n in c.items() if n >= min_count)
    return {ch: i + 4 for i, ch in enumerate(chars)}


def _enc_text(text: str, vocab: Dict[str, int], max_len: int, from_end: bool = True) -> List[int]:
    s = text[-max_len:] if (from_end and len(text) > max_len) else text[:max_len]
    ids = [vocab.get(ch, UNK) for ch in s]
    return ids if ids else [UNK]


def _encode_step_seq(prompt_text: str, tactic: str, vocab: Dict[str, int]) -> Tuple[List[int], int]:
    g = [vocab.get(ch, UNK) for ch in prompt_text[-GOAL_MAX:]]
    t = [vocab.get(ch, UNK) for ch in tactic[:TAC_MAX]] + [EOS]
    return g + [SEP] + t, len(g) + 1


def _prepare_control_step_examples(
    traj: Dict[str, Any],
    mode: ControlMode,
    vocab: Dict[str, int],
) -> List[Tuple[List[int], int]]:
    root = traj["root_state"]
    hist: List[AcceptedStepRecord] = []
    out: List[Tuple[List[int], int]] = []
    for tr in traj["transitions"]:
        prompt = format_control_input(root, tr["s_t"], hist, mode=mode, goal_max=GOAL_MAX, max_history_steps=4)
        out.append(_encode_step_seq(prompt, tr["a_t"], vocab))
        fb = StepFeedback(
            accepted=True,
            n_goals_before=int(tr["n_goals_before"]),
            n_goals_after=int(tr["n_goals_after"]),
            focus_changed=bool(tr["focus_changed"]),
            closed=bool(tr["closed"]),
        )
        hist.append(AcceptedStepRecord(tactic=tr["a_t"], feedback=fb))
    return out


def _batchify_flat(exs: List[Tuple[List[int], int]], dev: torch.device) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    B = len(exs)
    L = max(len(s) for s, _ in exs)
    ids = torch.full((B, L), PAD, dtype=torch.long)
    tgt = torch.full((B, L), -100, dtype=torch.long)
    keep = torch.zeros((B, L), dtype=torch.bool)
    for i, (s, p) in enumerate(exs):
        ids[i, : len(s)] = torch.tensor(s, dtype=torch.long)
        tgt[i, p - 1 : len(s) - 1] = torch.tensor(s[p:], dtype=torch.long)
        keep[i, : len(s)] = True
    return ids.to(dev), tgt.to(dev), keep.to(dev)


def _batchify_gru_trajs(
    trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    dev: torch.device,
) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    B = len(trajs)
    T = max(len(tr["transitions"]) for tr in trajs)
    enc_steps = []
    enc_s = []
    enc_a = []
    for tr in trajs:
        st_l, s_l, a_l = [], [], []
        for step in tr["transitions"]:
            prompt = format_control_input(tr["root_state"], step["s_t"], (), mode="state_only", goal_max=GOAL_MAX)
            st_l.append(_encode_step_seq(prompt, step["a_t"], vocab))
            s_l.append(_enc_text(step["s_t"], vocab, STATE_ENC_MAX, from_end=True))
            a_l.append(_enc_text(step["a_t"], vocab, ACT_ENC_MAX, from_end=False))
        enc_steps.append(st_l)
        enc_s.append(s_l)
        enc_a.append(a_l)

    L = max(len(seq) for tr in enc_steps for seq, _ in tr)
    Ls = max(len(x) for tr in enc_s for x in tr)
    La = max(len(x) for tr in enc_a for x in tr)

    step_ids = torch.full((B, T, L), PAD, dtype=torch.long)
    step_tgt = torch.full((B, T, L), -100, dtype=torch.long)
    step_keep = torch.zeros((B, T, L), dtype=torch.bool)
    step_mask = torch.zeros((B, T), dtype=torch.bool)
    s_seq = torch.full((B, T, Ls), PAD, dtype=torch.long)
    a_seq = torch.full((B, T, La), PAD, dtype=torch.long)
    f_seq = torch.zeros((B, T, FEEDBACK_DIM), dtype=torch.float32)

    for b, tr in enumerate(trajs):
        for t, step in enumerate(tr["transitions"]):
            seq, p = enc_steps[b][t]
            step_ids[b, t, : len(seq)] = torch.tensor(seq, dtype=torch.long)
            step_tgt[b, t, p - 1 : len(seq) - 1] = torch.tensor(seq[p:], dtype=torch.long)
            step_keep[b, t, : len(seq)] = True
            step_mask[b, t] = True
            s_seq[b, t, : len(enc_s[b][t])] = torch.tensor(enc_s[b][t], dtype=torch.long)
            a_seq[b, t, : len(enc_a[b][t])] = torch.tensor(enc_a[b][t], dtype=torch.long)
            fb = StepFeedback(
                accepted=True,
                n_goals_before=int(step["n_goals_before"]),
                n_goals_after=int(step["n_goals_after"]),
                focus_changed=bool(step["focus_changed"]),
                closed=bool(step["closed"]),
            )
            f_seq[b, t] = torch.tensor(fb.to_feature_vector(), dtype=torch.float32)

    return (
        s_seq.to(dev),
        a_seq.to(dev),
        f_seq.to(dev),
        step_ids.to(dev),
        step_tgt.to(dev),
        step_mask.to(dev),
        step_keep.to(dev),
    )


def _gru_chunk_nll_sum(
    model: PersistentMemoryPolicy,
    s_seq: torch.Tensor,
    a_seq: torch.Tensor,
    f_seq: torch.Tensor,
    sids: torch.Tensor,
    stgt: torch.Tensor,
    smask: torch.Tensor,
    skeep: torch.Tensor,
) -> Tuple[torch.Tensor, int]:
    """Exact causal GRU unroll + decoder NLL sum evaluated ONLY on valid (unpadded) trajectory steps."""
    memories = model.memory.unroll_prefix(s_seq, a_seq, f_seq)
    cond_all = model.memory.conditioning(memories)
    # Compact away padded steps for 3x faster & lower-VRAM decoding (mathematically identical)
    valid_ids = sids[smask]
    valid_tgt = stgt[smask]
    valid_keep = skeep[smask]
    valid_cond = cond_all[smask]
    # Trim sequence length to max valid length in this compacted batch
    max_len = int(valid_keep.sum(dim=1).max().item())
    valid_ids = valid_ids[:, :max_len]
    valid_tgt = valid_tgt[:, :max_len]
    valid_keep = valid_keep[:, :max_len]
    step_lp = model.decoder.tactic_log_prob(valid_ids, valid_tgt, cond=valid_cond, keep=valid_keep)
    n_chars = int((valid_tgt != -100).sum().item())
    return -step_lp.sum(), n_chars


def _eval_dev_nll(
    arm: ArmType,
    model: nn.Module,
    dev_trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    dev: torch.device,
) -> float:
    model.eval()
    tot_nll = 0.0
    tot_chars = 0
    mode_map: Dict[str, ControlMode] = {"P1-Plain": "state_only", "P1-Root": "root_plus_state", "P1-History": "explicit_history"}
    with torch.no_grad():
        for i in range(0, len(dev_trajs), 8):
            chunk = dev_trajs[i : i + 8]
            if arm == "P1-GRU":
                s_seq, a_seq, f_seq, sids, stgt, smask, skeep = _batchify_gru_trajs(chunk, vocab, dev)
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    nll_sum, n_c = _gru_chunk_nll_sum(model, s_seq, a_seq, f_seq, sids, stgt, smask, skeep)
                tot_nll += float(nll_sum.item())
                tot_chars += n_c
            else:
                exs = []
                for tr in chunk:
                    exs.extend(_prepare_control_step_examples(tr, mode_map[arm], vocab))
                ids, tgt, keep = _batchify_flat(exs, dev)
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    logits = model(ids, keep=keep)
                    nll_sum = F.cross_entropy(logits.float().transpose(1, 2), tgt, ignore_index=-100, reduction="sum")
                n_c = int((tgt != -100).sum().item())
                tot_nll += float(nll_sum.item())
                tot_chars += n_c
    model.train()
    return tot_nll / max(1, tot_chars)


def train_p1_arm(
    arm: ArmType,
    seed: int,
    train_trajs: List[Dict[str, Any]],
    dev_trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    out_dir: Path,
    steps: int = 4000,
    trajs_per_step: int = 16,
    lr_peak: float = 3e-4,
    warmup: int = 500,
    eval_every: int = 500,
    device: str = "cuda",
) -> Dict[str, Any]:
    t0 = time.time()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    if device == "cuda":
        torch.cuda.manual_seed_all(seed)

    dev = torch.device(device)
    nv = len(vocab) + 4
    d, n_layers, n_heads, ffn, maxlen = 256, 4, 8, 1024, GOAL_MAX + TAC_MAX + 4

    if arm == "P1-GRU":
        model: nn.Module = PersistentMemoryPolicy(nv, d=d, n_layers=n_layers, n_heads=n_heads, ffn=ffn, mem_dim=128, maxlen=maxlen)
    else:
        model = ConditionedCharDecoder(nv, d=d, n_layers=n_layers, n_heads=n_heads, ffn=ffn, maxlen=maxlen)
    model.to(dev).train()
    n_params = sum(p.numel() for p in model.parameters())

    opt = torch.optim.AdamW(model.parameters(), lr=lr_peak, betas=(0.9, 0.95), weight_decay=0.01)
    mode_map: Dict[str, ControlMode] = {"P1-Plain": "state_only", "P1-Root": "root_plus_state", "P1-History": "explicit_history"}

    # Identical trajectory sampling stream across all arms for a given seed!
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
    log_hist = []

    for st in range(1, steps + 1):
        if st <= warmup:
            lr = lr_peak * (st / warmup)
        else:
            prog = (st - warmup) / max(1, steps - warmup)
            lr = lr_peak * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog)))
        for pg in opt.param_groups:
            pg["lr"] = lr

        batch_trajs = _next_trajs(trajs_per_step)
        # Split into 2 micro-batches of 8 trajectories with exact whole-batch char-weighted normalization
        chunks = [batch_trajs[: trajs_per_step // 2], batch_trajs[trajs_per_step // 2 :]]
        opt.zero_grad(set_to_none=True)

        if arm == "P1-GRU":
            packed = [_batchify_gru_trajs(ch, vocab, dev) for ch in chunks]
            ntot = sum(int(((p[4] != -100) & p[5].unsqueeze(-1)).sum().item()) for p in packed)
            total_sup_chars += ntot
            loss_val = 0.0
            for s_seq, a_seq, f_seq, sids, stgt, smask, skeep in packed:
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    nll_sum, _ = _gru_chunk_nll_sum(model, s_seq, a_seq, f_seq, sids, stgt, smask, skeep)
                    loss = nll_sum / max(1, ntot)
                if not torch.isfinite(loss):
                    raise RuntimeError(f"Non-finite loss at step {st} arm={arm} seed={seed}")
                loss.backward()
                loss_val += float(loss.detach().item())
        else:
            packed_c = []
            for ch in chunks:
                exs = []
                for tr in ch:
                    exs.extend(_prepare_control_step_examples(tr, mode_map[arm], vocab))
                packed_c.append(_batchify_flat(exs, dev))
            ntot = sum(int((t != -100).sum().item()) for _, t, _ in packed_c)
            total_sup_chars += ntot
            loss_val = 0.0
            for ids, tgt, keep in packed_c:
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    logits = model(ids, keep=keep)
                    loss = F.cross_entropy(logits.float().transpose(1, 2), tgt, ignore_index=-100, reduction="sum") / max(1, ntot)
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
            dev_nll = _eval_dev_nll(arm, model, dev_trajs, vocab, dev)
            rec_e = {"step": st, "train_nll": round(loss_val, 4), "dev_nll": round(dev_nll, 4), "s": round(time.time() - t0, 1)}
            log_hist.append(rec_e)
            print(f"[{arm} s{seed}] step={st}/{steps} train={loss_val:.4f} dev={dev_nll:.4f} ({rec_e['s']}s)", flush=True)
            if dev_nll < best_dev:
                best_dev = dev_nll
                torch.save(model.state_dict(), out_dir / "best_weights.pt")

    torch.save(model.state_dict(), out_dir / "weights.pt")
    meta = {
        "arm": arm,
        "seed": seed,
        "n_params": n_params,
        "arch": {"d": d, "n_layers": n_layers, "n_heads": n_heads, "ffn": ffn, "mem_dim": 128 if arm == "P1-GRU" else 0, "maxlen": maxlen},
        "steps": steps,
        "trajs_per_step": trajs_per_step,
        "total_sup_chars": total_sup_chars,
        "best_dev_nll": round(best_dev, 4),
        "final_dev_nll": log_hist[-1]["dev_nll"] if log_hist else None,
        "max_grad_norm": round(max_gn, 4),
        "train_s": round(time.time() - t0, 2),
        "history": log_hist,
    }
    (out_dir / "result.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 Pillar 1 Trainer (4 ~5M D4 Arms x 2 Seeds)")
    ap.add_argument("--data-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1"))
    ap.add_argument("--ckpt-root", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/ckpts"))
    ap.add_argument("--arms", default="P1-Plain,P1-Root,P1-History,P1-GRU")
    ap.add_argument("--seeds", default="11,22")
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--trajs-per-step", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--warmup", type=int, default=500)
    ap.add_argument("--eval-every", type=int, default=500)
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/p1_train_agg.json"))
    args = ap.parse_args()

    train_trajs = [json.loads(l) for l in (args.data_dir / "p1_train.jsonl").open("r", encoding="utf-8") if l.strip()]
    dev_trajs = [json.loads(l) for l in (args.data_dir / "p1_dev_256.jsonl").open("r", encoding="utf-8") if l.strip()]

    vocab_path = args.data_dir / "vocab.json"
    if vocab_path.is_file():
        vocab = json.loads(vocab_path.read_text(encoding="utf-8"))
    else:
        vocab = build_vocab(train_trajs)
        vocab_path.write_text(json.dumps(vocab), encoding="utf-8")
        os.chmod(vocab_path, 0o600)

    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    results = []
    for arm in arms:
        for sd in seeds:
            out_dir = args.ckpt_root / f"{arm}_s{sd}"
            rec = train_p1_arm(
                arm=arm,  # type: ignore[arg-type]
                seed=sd,
                train_trajs=train_trajs,
                dev_trajs=dev_trajs,
                vocab=vocab,
                out_dir=out_dir,
                steps=args.steps,
                trajs_per_step=args.trajs_per_step,
                lr_peak=args.lr,
                warmup=args.warmup,
                eval_every=args.eval_every,
            )
            results.append(rec)

    agg = {"vocab_size": len(vocab) + 4, "n_train": len(train_trajs), "n_dev": len(dev_trajs), "runs": results}
    args.agg_out.write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
