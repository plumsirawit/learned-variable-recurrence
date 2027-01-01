#!/usr/bin/env python3
"""Stage 1 Pillar 2 Matched-Budget Replay Trainer (R0, EI-Uniform, EI-DiffMatched, EI-Reversal).

Reads ONE immutable counterfactual pool (`p2_collect_3600_items.jsonl`) and disjoint ATOM replay
(`p2_atom_replay.jsonl`), enforces the preregistered stop-early feasibility gate (>= 100 clean
repeatable-reversal roots), builds exact matched-budget positive sets, and fine-tunes 2 seeds
per arm from identical frozen `m1_b1_muon_s1` weights with fresh AdamW (`lr=1e-5`, 256 updates,
batch 64 = 16 pool + 48 ATOM replay, whole-batch character-weighted tactic+EOS CE).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import train_tacgen as tg  # noqa: E402

from programme_i.pillar2_reversals import (  # noqa: E402
    CandidateSlateEntry,
    ContinuationTrial,
    RootSlateResult,
    find_reversals_for_root,
)
from programme_i.policy_sampler import DEFAULT_CKPT_DIR, _strip_compiled_prefix  # noqa: E402

PAD, SEP, EOS, UNK = tg.PAD, tg.SEP, tg.EOS, tg.UNK
TAC_MAX = 192


def _quantile_bucket(val: float, cuts: Tuple[float, float, float]) -> int:
    if val <= cuts[0]:
        return 0
    if val <= cuts[1]:
        return 1
    if val <= cuts[2]:
        return 2
    return 3


def extract_arm_pools(items_path: Path, min_repeatable_roots: int = 100) -> Tuple[Dict[str, List[Tuple[str, str]]], Dict[str, Any]]:
    """Build exact EI-Uniform, EI-Reversal, and EI-DiffMatched positive pools from one immutable file."""
    raw_rows = [json.loads(line) for line in items_path.open("r", encoding="utf-8") if line.strip()]

    clean_roots = []
    n_infra = 0
    all_win_records: List[Dict[str, Any]] = []
    rev_win_records: List[Dict[str, Any]] = []
    nonrev_win_records: List[Dict[str, Any]] = []
    repeatable_root_ids: set[str] = set()

    for d in raw_rows:
        cands = tuple(
            CandidateSlateEntry(
                rank=c["rank"],
                proposal_logprob=c["proposal_logprob"],
                forecast_prob=c.get("forecast_prob"),
                executable=c["executable"],
                check_outcome=c["check_outcome"],
                check_elapsed_s=c["check_elapsed_s"],
                continuations=tuple(ContinuationTrial(**ct) for ct in c["continuations"]),
                tactic=c.get("tactic", ""),
            )
            for c in d["candidates"]
        )
        rs = RootSlateResult(root_id=d["root_id"], family_id=d["family_id"], candidates=cands, seeds=tuple(d["seeds"]))
        info = find_reversals_for_root(rs)
        if info["excluded_infra"]:
            n_infra += 1
            continue
        clean_roots.append(d)
        root_state = d.get("root_state", "")
        cfg = d.get("config", "")
        rlen = "2-3" if int(d.get("reference_n_actions", 2)) <= 3 else "4+"
        n_exec = sum(1 for c in cands if c.executable)

        rep_win_ranks = {lo for _, lo in info["repeatable_pairs"]}
        if rep_win_ranks:
            repeatable_root_ids.add(d["root_id"])

        for c in cands:
            tac = c.tactic.strip()
            if not tac or not root_state:
                continue
            won_any = c.check_outcome == "verified" or any(ct.cold_verified for ct in c.continuations)
            if not won_any:
                continue
            rec = {
                "root_id": d["root_id"],
                "family_id": d["family_id"],
                "config": cfg,
                "rlen": rlen,
                "n_exec": min(n_exec, 4),
                "lp": float(c.proposal_logprob),
                "goal": root_state,
                "tactic": tac,
                "is_rep_rev": c.rank in rep_win_ranks,
            }
            all_win_records.append(rec)
            if rec["is_rep_rev"]:
                rev_win_records.append(rec)
            else:
                nonrev_win_records.append(rec)

    if len(repeatable_root_ids) < min_repeatable_roots:
        raise RuntimeError(
            f"Preregistered stop-early feasibility gate triggered: only {len(repeatable_root_ids)} "
            f"clean repeatable-reversal roots (< {min_repeatable_roots}). Stop Pillar 2 and report yield."
        )

    # Compute logprob quartiles across all winning records for difficulty matching
    lps = sorted(r["lp"] for r in all_win_records)
    cuts = (
        lps[len(lps) // 4],
        lps[len(lps) // 2],
        lps[(3 * len(lps)) // 4],
    )
    for r in all_win_records:
        r["lp_q"] = _quantile_bucket(r["lp"], cuts)

    # Difficulty-matched pool: match each EI-Reversal record to a disjoint non-reversal winner
    # on (config, rlen, n_exec, lp_q), relaxing progressively if exact bucket empties
    rng = random.Random(20270102)
    pool_nonrev = list(nonrev_win_records)
    rng.shuffle(pool_nonrev)
    used_idx: set[int] = set()
    matched_records: List[Dict[str, Any]] = []
    match_level_counts: Counter = Counter()

    def _find_match(target: Dict[str, Any]) -> Tuple[Optional[int], str]:
        predicates = [
            ("exact_4", lambda r: (r["config"], r["rlen"], r["n_exec"], r["lp_q"]) == (target["config"], target["rlen"], target["n_exec"], target["lp_q"])),
            ("drop_cfg", lambda r: (r["rlen"], r["n_exec"], r["lp_q"]) == (target["rlen"], target["n_exec"], target["lp_q"])),
            ("drop_nexec", lambda r: (r["rlen"], r["lp_q"]) == (target["rlen"], target["lp_q"])),
            ("rlen_only", lambda r: r["rlen"] == target["rlen"]),
            ("any_nonrev", lambda r: True),
        ]
        for lvl, pred in predicates:
            for idx, cand in enumerate(pool_nonrev):
                if idx not in used_idx and pred(cand):
                    return idx, lvl
        return None, "unmatched"

    for tgt in rev_win_records:
        idx, lvl = _find_match(tgt)
        match_level_counts[lvl] += 1
        if idx is not None:
            used_idx.add(idx)
            matched_records.append(pool_nonrev[idx])

    pools = {
        "EI-Uniform": [(r["goal"], r["tactic"]) for r in all_win_records],
        "EI-DiffMatched": [(r["goal"], r["tactic"]) for r in matched_records],
        "EI-Reversal": [(r["goal"], r["tactic"]) for r in rev_win_records],
    }
    stats = {
        "raw_roots": len(raw_rows),
        "infra_excluded": n_infra,
        "clean_roots": len(clean_roots),
        "repeatable_reversal_roots": len(repeatable_root_ids),
        "pool_sizes": {k: len(v) for k, v in pools.items()},
        "unique_pairs": {k: len(set(v)) for k, v in pools.items()},
        "diffmatch_levels": dict(match_level_counts),
        "logprob_quartile_cuts": [round(x, 4) for x in cuts],
    }
    return pools, stats


def _encode_pair(goal: str, tac: str, vocab: Dict[str, int], goal_max: int) -> Tuple[List[int], int]:
    g = [vocab.get(ch, UNK) for ch in goal[-goal_max:]]
    t = [vocab.get(ch, UNK) for ch in tac[:TAC_MAX]] + [EOS]
    return g + [SEP] + t, len(g) + 1


def _batchify(exs: List[Tuple[List[int], int]], dev: torch.device) -> Tuple[torch.Tensor, torch.Tensor]:
    T = max(len(s) for s, _ in exs)
    ids = torch.full((len(exs), T), PAD, dtype=torch.long)
    tgt = torch.full((len(exs), T), -100, dtype=torch.long)
    for i, (s, p) in enumerate(exs):
        ids[i, : len(s)] = torch.tensor(s, dtype=torch.long)
        tgt[i, p - 1 : len(s) - 1] = torch.tensor(s[p:], dtype=torch.long)
    return ids.to(dev), tgt.to(dev)


def train_one_arm(
    arm: str,
    seed: int,
    parent_dir: Path,
    pool_pairs: List[Tuple[str, str]],
    replay_pairs: List[Tuple[str, str]],
    out_dir: Path,
    steps: int = 256,
    batch_size: int = 64,
    pool_per_batch: int = 16,
    lr_peak: float = 1e-5,
    warmup: int = 32,
    cooldown: int = 32,
    device: str = "cuda",
) -> Dict[str, Any]:
    """Run one deterministic matched-budget fine-tuning job and save in FrozenTacGenPolicy layout."""
    t0 = time.time()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    if device == "cuda":
        torch.cuda.manual_seed_all(seed)

    parent_meta = json.loads((parent_dir / "result.json").read_text(encoding="utf-8"))
    spec = dict(parent_meta["spec"])
    vocab = json.loads((parent_dir / "vocab.json").read_text(encoding="utf-8"))
    goal_max = int(spec.get("goal_max", 1200))
    nv = len(vocab) + 4
    tg.GOAL_MAX = max(tg.GOAL_MAX, goal_max)

    dev = torch.device(device)
    model = tg.model_from_spec(spec, nv, vocab)
    raw_sd = torch.load(parent_dir / "weights.pt", map_location="cpu", weights_only=False)
    if isinstance(raw_sd, dict) and "model" in raw_sd and isinstance(raw_sd["model"], dict):
        raw_sd = raw_sd["model"]
    model.load_state_dict(_strip_compiled_prefix(raw_sd))
    model.to(dev).train()

    opt = torch.optim.AdamW(model.parameters(), lr=lr_peak, betas=(0.9, 0.95), weight_decay=0.01)

    enc_pool = [_encode_pair(g, t, vocab, goal_max) for g, t in pool_pairs] if pool_pairs else []
    enc_rep = [_encode_pair(g, t, vocab, goal_max) for g, t in replay_pairs]
    n_pool_b = pool_per_batch if enc_pool else 0
    n_rep_b = batch_size - n_pool_b

    # Deterministic shuffled cycling through pool & replay
    pool_idx: List[int] = []
    rep_idx: List[int] = []

    def _next_pool(k: int) -> List[Tuple[List[int], int]]:
        nonlocal pool_idx
        out = []
        while len(out) < k:
            if not pool_idx:
                pool_idx = list(range(len(enc_pool)))
                rng.shuffle(pool_idx)
            out.append(enc_pool[pool_idx.pop()])
        return out

    def _next_rep(k: int) -> List[Tuple[List[int], int]]:
        nonlocal rep_idx
        out = []
        while len(out) < k:
            if not rep_idx:
                rep_idx = list(range(len(enc_rep)))
                rng.shuffle(rep_idx)
            out.append(enc_rep[rep_idx.pop()])
        return out

    # Micro-batching (4 micro-batches of 16) with exact whole-batch char-weighted normalization
    n_mb = 4
    mb_sz = batch_size // n_mb
    total_sup_chars = 0
    losses: List[float] = []
    max_grad_norm = 0.0

    for st in range(1, steps + 1):
        # Warmup -> flat -> linear cooldown
        if st <= warmup:
            lr = lr_peak * (st / warmup)
        elif st > steps - cooldown:
            rem = max(0, steps - st)
            lr = lr_peak * (rem / cooldown)
        else:
            lr = lr_peak
        for pg in opt.param_groups:
            pg["lr"] = lr

        batch_exs = (_next_pool(n_pool_b) if n_pool_b else []) + _next_rep(n_rep_b)
        rng.shuffle(batch_exs)
        mbs = [_batchify(batch_exs[i * mb_sz : (i + 1) * mb_sz], dev) for i in range(n_mb)]
        ntot = sum(int((t != -100).sum().item()) for _, t in mbs)
        total_sup_chars += ntot

        opt.zero_grad(set_to_none=True)
        loss_val = 0.0
        for ids, tgt in mbs:
            with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                logits = model(ids)
                loss = F.cross_entropy(logits.float().view(-1, nv), tgt.view(-1), ignore_index=-100, reduction="sum") / ntot
            if not torch.isfinite(loss):
                raise RuntimeError(f"Non-finite loss at step {st} for arm={arm} seed={seed}")
            loss.backward()
            loss_val += float(loss.detach().item())

        gn = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item())
        if not math.isfinite(gn):
            raise RuntimeError(f"Non-finite grad_norm at step {st} for arm={arm} seed={seed}")
        max_grad_norm = max(max_grad_norm, gn)
        opt.step()
        losses.append(loss_val)

    out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(out_dir, 0o700)
    torch.save(model.state_dict(), out_dir / "weights.pt")
    shutil.copy(parent_dir / "vocab.json", out_dir / "vocab.json")
    new_spec = dict(spec)
    new_spec["name"] = f"p2_{arm}_s{seed}"
    new_spec["seed"] = seed
    rec = {
        "spec": new_spec,
        "arm": arm,
        "seed": seed,
        "parent": str(parent_dir.name),
        "n_params": sum(p.numel() for p in model.parameters()),
        "steps": steps,
        "batch_size": batch_size,
        "pool_per_batch": n_pool_b,
        "pool_size": len(pool_pairs),
        "effective_pool_epochs": round((steps * n_pool_b) / len(pool_pairs), 3) if pool_pairs else 0.0,
        "total_sup_chars": total_sup_chars,
        "loss_first10": round(sum(losses[:10]) / min(10, len(losses)), 4),
        "loss_last10": round(sum(losses[-10:]) / min(10, len(losses)), 4),
        "max_grad_norm": round(max_grad_norm, 4),
        "train_s": round(time.time() - t0, 2),
    }
    (out_dir / "result.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 Pillar 2 Matched-Budget Replay Trainer")
    ap.add_argument("--items", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/p2_collect_3600_items.jsonl"))
    ap.add_argument("--replay", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p2_atom_replay.jsonl"))
    ap.add_argument("--parent-dir", type=Path, default=DEFAULT_CKPT_DIR)
    ap.add_argument("--ckpt-root", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/ckpts"))
    ap.add_argument("--seeds", default="11,22")
    ap.add_argument("--steps", type=int, default=256)
    ap.add_argument("--min-repeatable-roots", type=int, default=100)
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/p2_train_agg.json"))
    args = ap.parse_args()

    pools, pool_stats = extract_arm_pools(args.items, min_repeatable_roots=args.min_repeatable_roots)
    replay_rows = [json.loads(l) for l in args.replay.open("r", encoding="utf-8") if l.strip()]
    replay_pairs = [(r["goal"], r["tactic"]) for r in replay_rows]
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    arm_defs = [
        ("R0", [], 0),
        ("EI-Uniform", pools["EI-Uniform"], 16),
        ("EI-DiffMatched", pools["EI-DiffMatched"], 16),
        ("EI-Reversal", pools["EI-Reversal"], 16),
    ]
    run_recs = []
    for arm, ppairs, p_per_b in arm_defs:
        for sd in seeds:
            out_dir = args.ckpt_root / f"p2_{arm}_s{sd}"
            rec = train_one_arm(
                arm=arm,
                seed=sd,
                parent_dir=args.parent_dir,
                pool_pairs=ppairs,
                replay_pairs=replay_pairs,
                out_dir=out_dir,
                steps=args.steps,
                pool_per_batch=p_per_b,
            )
            run_recs.append(rec)
            print(f"[DONE] {arm} s{sd}: loss {rec['loss_first10']}->{rec['loss_last10']} chars={rec['total_sup_chars']} ({rec['train_s']}s)", flush=True)

    agg = {"pool_stats": pool_stats, "runs": run_recs}
    args.agg_out.write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
