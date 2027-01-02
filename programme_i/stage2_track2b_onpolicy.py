#!/usr/bin/env python3
"""Stage 2 Track 2B: On-Policy EI Rescue Test for Cross-Step Memory (`P1-GRU` vs `P1-Plain`).

Tests whether closing teacher-forced exposure bias via on-policy EI fine-tuning rescues
128-d GRU cross-step memory (`P1-GRU`) relative to matched on-policy EI `P1-Plain`:

  1. `--mode collect`:
       Runs best-first search (`B=32` Lean calls, `T_wall=20s`, `k=8`, Lean 4.37.0-rc2 + driver v2)
       on `1,500` deterministic `>= 4`-action `P1-Train` roots using Stage 1 `P1-Plain` and
       `P1-GRU` (`s11, s22`), saving all cold-verified self-generated trajectories
       `(s_t, a_t, n_goals_before, n_goals_after, focus_changed, closed, s_next)`.

  2. `--mode train`:
       Fine-tunes `P1-Plain_s{11,22} -> P1-Plain-OnPolicy_s{11,22}` and
       `P1-GRU_s{11,22} -> P1-GRU-OnPolicy_s{11,22}` for `500` identical updates (`trajs_per_step=16`:
       exact `50%` own cold-verified on-policy trajectories + `50%` gold `P1-Train` replay,
       AdamW `lr=1e-4` with 50 warmup, cosine to `1e-5`, `clip=1.0`, `bf16`).

  3. `--mode analyze`:
       Analyzes `S2-Test` (`512 x 2 = 1,024` paired trials, evaluated via `stage1_p1_eval.py`
       with `--use-final` / `weights.pt` at `T_wall=20s` and `B=32`) for:
       - `P1-Plain` (teacher-forced) vs `P1-GRU` (teacher-forced)
       - `P1-GRU-OnPolicy` vs `P1-GRU` (exposure-bias recovery)
       - `P1-Plain-OnPolicy` vs `P1-Plain` (matched EI gain)
       - `P1-GRU-OnPolicy` vs `P1-Plain-OnPolicy` (head-to-head with matched on-policy EI!)
       - `P1-GRU-OnPolicy_freeze` vs `P1-GRU-OnPolicy` (causal memory check)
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
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from programme_i.branch_search import BranchMemoryManager
from programme_i.census_replay import detect_focus_change
from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.memory import PersistentMemoryPolicy, StepFeedback
from programme_i.persistence import ConditionedCharDecoder
from programme_i.run_pillar2_reversals import _reach_path
from programme_i.stage1_p1_eval import P1PolicyRunner
from programme_i.stage1_p1_train import (
    ACT_ENC_MAX,
    GOAL_MAX,
    STATE_ENC_MAX,
    _batchify_flat,
    _batchify_gru_trajs,
    _enc_text,
    _eval_dev_nll,
    _gru_chunk_nll_sum,
    _prepare_control_step_examples,
)
from programme_i.stats import paired_family_bootstrap_ci


def select_collect_roots(p1_train_path: Path, n_roots: int = 1500, seed: int = 2027010220) -> List[Dict[str, Any]]:
    rows = [json.loads(l) for l in p1_train_path.open("r", encoding="utf-8") if l.strip()]
    ge4 = [r for r in rows if int(r["n_actions"]) >= 4]
    rng = random.Random(seed)
    rng.shuffle(ge4)
    return ge4[:n_roots]


def collect_one_onpolicy_traj(
    item: Dict[str, Any],
    pol: P1PolicyRunner,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    max_calls: int = 32,
    wall_budget_s: float = 20.0,
    k: int = 8,
    seed: int = 9001,
) -> Optional[Dict[str, Any]]:
    """Run B=32 search on a P1-Train root and return the cold-verified self-generated trajectory if solved."""
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    rid = item["root_id"]
    fid = item["family_id"]
    target_text = item["target_text"]
    other_s = int(item.get("other_sorries", 0))

    mgr = BranchMemoryManager(
        memory_module=pol.memory_module,
        encode_state=lambda s: torch.tensor(_enc_text(s, pol.vocab, STATE_ENC_MAX, from_end=True), dtype=torch.long),
        encode_action=lambda a: torch.tensor(_enc_text(a, pol.vocab, ACT_ENC_MAX, from_end=False), dtype=torch.long),
        dedup_policy="state_only",
        device=pol.dev,
    )

    with tempfile.TemporaryDirectory(prefix="pi_2bcol_", dir="/tmp/lvr-spongn/programme_i/stage2/runs") as wdir:
        os.chmod(wdir, 0o700)
        cmd_fifo = os.path.join(wdir, "cmd.fifo")
        resp_fifo = os.path.join(wdir, "resp.fifo")
        tfile = os.path.join(wdir, "target.lean")
        errlog = os.path.join(wdir, "stderr.log")
        try:
            info = mktemp_mod.write_temp(tfile, target_text, cmd_fifo, resp_fifo)
        except Exception:
            return None
        other_s = int(info.get("other_sorries_kept", other_s))
        drv = driver_py_mod.Driver(
            str(lean_repo), str(toolchain_bin), tfile, cmd_fifo, resp_fifo, tac_timeout=10.0, stderr_path=errlog
        )
        try:
            drv.start()
            init_goals = drv.initial(timeout=150.0)
            if init_goals is None:
                return None
            root_state = "\n".join(init_goals)
            t0 = time.perf_counter()

            root_node = mgr.init_root(root_state, open_obligations=init_goals)
            # Track exact per-node transition list from root for clean trajectory reconstruction
            node_trans: Dict[int, List[Dict[str, Any]]] = {root_node.node_id: []}
            ctr = itertools.count()
            heap: List[Tuple[float, int, int]] = [(0.0, next(ctr), root_node.node_id)]
            lean_calls = 0
            expansions = 0
            found_trans: Optional[List[Dict[str, Any]]] = None
            infra_fault = False

            while heap and lean_calls < max_calls and (time.perf_counter() - t0) < wall_budget_s:
                pri, _, nid = heapq.heappop(heap)
                node = mgr.get_node(nid)
                expansions += 1
                heapq.heappush(heap, (pri + 2.0, next(ctr), nid))
                if not _reach_path(drv, root_state, node.path):
                    infra_fault = True
                    break
                prompt_text = mgr.format_policy_input(node, mode="state_only", goal_max=GOAL_MAX)
                cands = pol.sample(prompt_text, node.memory, k=k, temp=1.0, sample_seed=seed, file=rid, decl=f"c{expansions}")
                for tac, lp in cands:
                    if lean_calls >= max_calls or (time.perf_counter() - t0) >= wall_budget_s:
                        break
                    lean_calls += 1
                    st, goals = drv.tactic(tac)
                    if st is None:
                        infra_fault = True
                        break
                    if st == "C":
                        last_tr = {
                            "s_t": node.state_text,
                            "a_t": tac,
                            "n_goals_before": len(node.open_obligations),
                            "n_goals_after": 0,
                            "focus_changed": True,
                            "closed": True,
                            "s_next": "",
                        }
                        found_trans = node_trans[nid] + [last_tr]
                        break
                    if st == "O":
                        nxt_state = "\n".join(goals)
                        fc = detect_focus_change(node.state_text, nxt_state)
                        fb = StepFeedback(True, len(node.open_obligations), len(goals), fc, False)
                        child = mgr.expand_accepted_child(
                            node, tac, nxt_state, fb, step_logprob=lp, open_obligations=goals, check_dedup=True
                        )
                        if child is not None:
                            node_trans[child.node_id] = node_trans[nid] + [
                                {
                                    "s_t": node.state_text,
                                    "a_t": tac,
                                    "n_goals_before": len(node.open_obligations),
                                    "n_goals_after": len(goals),
                                    "focus_changed": fc,
                                    "closed": False,
                                    "s_next": nxt_state,
                                }
                            ]
                            heapq.heappush(heap, (-child.logprob_sum, next(ctr), child.node_id))
                        u_st, _ = drv.undo()
                        if u_st != "O" and not _reach_path(drv, root_state, node.path):
                            infra_fault = True
                            break
                if found_trans is not None or infra_fault:
                    break

            drv.end(timeout=10.0)
            if found_trans is None or infra_fault:
                return None
            tacs = [tr["a_t"] for tr in found_trans]
            ts = search_mod.TheoremSearch(None, str(lean_repo), str(toolchain_bin), wdir, "ver")
            ver_ok, _, _, _ = ts._verify(target_text, tacs, other_s)
            if not ver_ok:
                return None
            return {
                "root_id": rid,
                "family_id": fid,
                "config": item.get("config", ""),
                "n_actions": len(found_trans),
                "root_state": root_state,
                "transitions": found_trans,
                "lean_calls": lean_calls,
            }
        finally:
            drv.close()


def finetune_onpolicy(
    arm: str,
    seed: int,
    init_ckpt: Path,
    onpolicy_trajs: List[Dict[str, Any]],
    gold_trajs: List[Dict[str, Any]],
    dev_trajs: List[Dict[str, Any]],
    out_dir: Path,
    steps: int = 500,
    trajs_per_step: int = 16,
    lr_peak: float = 1e-4,
    warmup: int = 50,
    eval_every: int = 100,
    device: str = "cuda",
) -> Dict[str, Any]:
    """500-step matched on-policy EI fine-tune (50% own cold-verified on-policy + 50% gold replay)."""
    t0 = time.time()
    rng = random.Random(seed + 2027)
    torch.manual_seed(seed + 2027)
    if device == "cuda":
        torch.cuda.manual_seed_all(seed + 2027)

    dev = torch.device(device)
    init_meta = json.loads((init_ckpt / "result.json").read_text(encoding="utf-8"))
    vocab: Dict[str, int] = json.loads((init_ckpt / "vocab.json").read_text(encoding="utf-8"))
    arch = init_meta["arch"]
    nv = len(vocab) + 4
    if arm == "P1-GRU":
        model: nn.Module = PersistentMemoryPolicy(
            nv, d=arch["d"], n_layers=arch["n_layers"], n_heads=arch["n_heads"],
            ffn=arch["ffn"], mem_dim=arch["mem_dim"], maxlen=arch["maxlen"],
        )
    else:
        model = ConditionedCharDecoder(
            nv, d=arch["d"], n_layers=arch["n_layers"], n_heads=arch["n_heads"],
            ffn=arch["ffn"], maxlen=arch["maxlen"],
        )
    wfile = init_ckpt / ("best_weights.pt" if (init_ckpt / "best_weights.pt").is_file() else "weights.pt")
    model.load_state_dict(torch.load(wfile, map_location="cpu", weights_only=False))
    model.to(dev).train()

    opt = torch.optim.AdamW(model.parameters(), lr=lr_peak, betas=(0.9, 0.95), weight_decay=0.01)
    op_ord: List[int] = []
    gd_ord: List[int] = []

    def _draw(pool: List[Dict[str, Any]], ord_list: List[int], k: int) -> List[Dict[str, Any]]:
        out = []
        while len(out) < k:
            if not ord_list:
                ord_list.extend(range(len(pool)))
                rng.shuffle(ord_list)
            out.append(pool[ord_list.pop()])
        return out

    out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(out_dir, 0o700)
    (out_dir / "vocab.json").write_text(json.dumps(vocab), encoding="utf-8")

    d0 = _eval_dev_nll(arm, model, dev_trajs, vocab, dev)  # type: ignore[arg-type]
    hist = [{"step": 0, "train_nll": None, "dev_nll": round(d0, 4), "s": round(time.time() - t0, 1)}]
    print(f"[{arm}-OnPolicy s{seed}] step=0/{steps} dev={d0:.4f} (onpolicy_pool={len(onpolicy_trajs)})", flush=True)

    half = trajs_per_step // 2
    total_sup_chars = 0
    max_gn = 0.0

    for st in range(1, steps + 1):
        if st <= warmup:
            lr = lr_peak * (st / warmup)
        else:
            prog = (st - warmup) / max(1, steps - warmup)
            lr = lr_peak * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog)))
        for pg in opt.param_groups:
            pg["lr"] = lr

        batch = _draw(onpolicy_trajs, op_ord, half) + _draw(gold_trajs, gd_ord, trajs_per_step - half)
        rng.shuffle(batch)
        chunks = [batch[: half], batch[half :]]
        opt.zero_grad(set_to_none=True)

        if arm == "P1-GRU":
            packed = [_batchify_gru_trajs(ch, vocab, dev) for ch in chunks]
            ntot = sum(int(((p[4] != -100) & p[5].unsqueeze(-1)).sum().item()) for p in packed)
            total_sup_chars += ntot
            loss_val = 0.0
            for s_seq, a_seq, f_seq, sids, stgt, smask, skeep in packed:
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    nll_sum, _ = _gru_chunk_nll_sum(model, s_seq, a_seq, f_seq, sids, stgt, smask, skeep)  # type: ignore[arg-type]
                    loss = nll_sum / max(1, ntot)
                if not torch.isfinite(loss):
                    raise RuntimeError(f"Non-finite loss at step {st} {arm}-OnPolicy s{seed}")
                loss.backward()
                loss_val += float(loss.detach().item())
        else:
            packed_c = []
            for ch in chunks:
                exs = []
                for tr in ch:
                    exs.extend(_prepare_control_step_examples(tr, "state_only", vocab))
                packed_c.append(_batchify_flat(exs, dev))
            ntot = sum(int((t != -100).sum().item()) for _, t, _ in packed_c)
            total_sup_chars += ntot
            loss_val = 0.0
            for ids, tgt, keep in packed_c:
                with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == "cuda"):
                    logits = model(ids, keep=keep)
                    loss = F.cross_entropy(logits.float().transpose(1, 2), tgt, ignore_index=-100, reduction="sum") / max(1, ntot)
                if not torch.isfinite(loss):
                    raise RuntimeError(f"Non-finite loss at step {st} {arm}-OnPolicy s{seed}")
                loss.backward()
                loss_val += float(loss.detach().item())

        gn = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item())
        if not math.isfinite(gn):
            raise RuntimeError(f"Non-finite grad_norm at step {st} {arm}-OnPolicy s{seed}")
        max_gn = max(max_gn, gn)
        opt.step()

        if st % eval_every == 0 or st == steps:
            dn = _eval_dev_nll(arm, model, dev_trajs, vocab, dev)  # type: ignore[arg-type]
            rec = {"step": st, "train_nll": round(loss_val, 4), "dev_nll": round(dn, 4), "s": round(time.time() - t0, 1)}
            hist.append(rec)
            print(f"[{arm}-OnPolicy s{seed}] step={st}/{steps} train={loss_val:.4f} dev={dn:.4f} ({rec['s']}s)", flush=True)

    # Save final step-500 on-policy EI weights as BOTH weights.pt and best_weights.pt so P1PolicyRunner loads step 500
    torch.save(model.state_dict(), out_dir / "weights.pt")
    torch.save(model.state_dict(), out_dir / "best_weights.pt")
    meta = {
        "arm": arm,  # preserve P1-Plain / P1-GRU so P1PolicyRunner uses exact architecture & BranchMemoryManager
        "stage2_arm": f"{arm}-OnPolicy",
        "seed": seed,
        "init_ckpt": str(init_ckpt),
        "n_params": sum(p.numel() for p in model.parameters()),
        "arch": arch,
        "onpolicy_pool_n": len(onpolicy_trajs),
        "onpolicy_mean_actions": round(sum(int(r["n_actions"]) for r in onpolicy_trajs) / max(1, len(onpolicy_trajs)), 2),
        "steps": steps,
        "trajs_per_step": trajs_per_step,
        "total_sup_chars": total_sup_chars,
        "final_dev_nll": hist[-1]["dev_nll"],
        "max_grad_norm": round(max_gn, 4),
        "train_s": round(time.time() - t0, 2),
        "history": hist,
    }
    (out_dir / "result.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def analyze_track2b(eval_dir: Path, seeds: List[int], agg_out: Path) -> None:
    arms = ["P1-Plain", "P1-GRU", "P1-Plain-OnPolicy", "P1-GRU-OnPolicy", "P1-GRU-OnPolicy_freeze"]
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
        ("P1-GRU-OnPolicy_vs_P1-Plain-OnPolicy", "P1-GRU-OnPolicy", "P1-Plain-OnPolicy"),
        ("P1-GRU-OnPolicy_vs_P1-GRU", "P1-GRU-OnPolicy", "P1-GRU"),
        ("P1-Plain-OnPolicy_vs_P1-Plain", "P1-Plain-OnPolicy", "P1-Plain"),
        ("P1-GRU_vs_P1-Plain", "P1-GRU", "P1-Plain"),
        ("P1-GRU-OnPolicy_vs_P1-Plain", "P1-GRU-OnPolicy", "P1-Plain"),
        ("P1-GRU-OnPolicy_freeze_vs_P1-GRU-OnPolicy", "P1-GRU-OnPolicy_freeze", "P1-GRU-OnPolicy"),
    ]
    wall_c = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_wall")) for k, a, b in defs if a in summary and b in summary}
    b32_c = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_b32")) for k, a, b in defs if a in summary and b in summary}
    out = {"arms": summary, "wall_contrasts": wall_c, "b32_contrasts": b32_c}
    agg_out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 2 Track 2B Runner (On-Policy EI Rescue of P1-GRU)")
    ap.add_argument("--mode", choices=["collect", "train", "analyze"], required=True)
    ap.add_argument("--p1-data-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1"))
    ap.add_argument("--s1-ckpt-root", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/ckpts"))
    ap.add_argument("--s2-ckpt-root", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/ckpts"))
    ap.add_argument("--collect-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/data/track2b_onpolicy"))
    ap.add_argument("--ckpt-dir", type=Path)
    ap.add_argument("--n-roots", type=int, default=1500)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--max-calls", type=int, default=32)
    ap.add_argument("--wall-s", type=float, default=20.0)
    ap.add_argument("--steps", type=int, default=500)
    ap.add_argument("--seeds", default="11,22")
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--items-out", type=Path)
    ap.add_argument("--eval-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/runs/track2b_eval"))
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/runs/track2b_agg.json"))
    args = ap.parse_args()

    if args.mode == "collect":
        verify_driver_v2_file(args.driver_body)
        sh_i, sh_n = (int(x) for x in args.shard.split("/"))
        roots = select_collect_roots(args.p1_data_dir / "p1_train.jsonl", n_roots=args.n_roots)
        pol = P1PolicyRunner(args.ckpt_dir, device="cuda")
        args.items_out.parent.mkdir(parents=True, exist_ok=True)
        with args.items_out.open("w", encoding="utf-8") as fout:
            for idx, it in enumerate(roots):
                if idx % sh_n != sh_i:
                    continue
                rec = collect_one_onpolicy_traj(
                    it, pol, args.driver_body, args.lean_repo, args.toolchain_bin,
                    max_calls=args.max_calls, wall_budget_s=args.wall_s,
                )
                if rec is not None:
                    fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fout.flush()
        os.chmod(args.items_out, 0o600)
        return

    if args.mode == "train":
        gold_trajs = [json.loads(l) for l in (args.p1_data_dir / "p1_train.jsonl").open("r", encoding="utf-8") if l.strip()]
        dev_trajs = [json.loads(l) for l in (args.p1_data_dir / "p1_dev_256.jsonl").open("r", encoding="utf-8") if l.strip()]
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        recs = []
        for arm in ("P1-Plain", "P1-GRU"):
            for sd in seeds:
                op_path = args.collect_dir / f"{arm}_s{sd}_onpolicy.jsonl"
                op_trajs = [json.loads(l) for l in op_path.open("r", encoding="utf-8") if l.strip()]
                assert len(op_trajs) >= 50, f"Too few on-policy trajectories in {op_path}: {len(op_trajs)}"
                out_dir = args.s2_ckpt_root / f"{arm}-OnPolicy_s{sd}"
                recs.append(
                    finetune_onpolicy(
                        arm, sd, args.s1_ckpt_root / f"{arm}_s{sd}", op_trajs, gold_trajs, dev_trajs, out_dir, steps=args.steps
                    )
                )
        args.agg_out.parent.mkdir(parents=True, exist_ok=True)
        args.agg_out.write_text(json.dumps({"runs": recs}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"runs": recs}, indent=2))
        return

    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
    analyze_track2b(args.eval_dir, seeds, args.agg_out)


if __name__ == "__main__":
    main()
