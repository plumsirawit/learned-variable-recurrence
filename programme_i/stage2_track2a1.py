#!/usr/bin/env python3
"""Stage 2 Track 2A-1: Single-Frontier Confirmation & Diversity Controls for I3-Local (K=8).

Preregistered confirmation on fresh disjoint `S2-Test` (`512` cold-verified `>= 4`-action families)
across `3` seeds (`s11, s22, s33` = `1,536` paired trials per arm):

  1. `--mode train`:
       - Trains parameter-matched `Plain-PM` (`ConditionedCharDecoder`, `d=256, L=4, h=8, ffn=1120`,
         `3,407,488` params — within `0.29%` of `I3-Local`'s `3,397,640` params) for seeds `11, 22, 33`
         on the exact same `P1-Train` stream (`3,000` steps, `trajs_per_step=16`, AdamW `lr=3e-4`,
         `300` warmup, cosine to `3e-5`, best `P1-Dev` checkpoint).
       - Trains fresh `I3-Local` seed `33` (`train_i3(objective='local', seed=33, steps=3000)`) while
         reusing identical Stage 1 checkpoints `I3-local_s11` and `I3-local_s22`.

  2. `--mode eval`:
       Single-frontier best-first search (NO forced restarts, `state_only` dedup, `k=8`,
       `T_wall = 20.0 s` AND simultaneous `B = 32` Lean calls, cold full-file Lean 4.37.0-rc2 +
       driver v2 verification) for all 6 preregistered arms:
       - `Plain-PM_T1.0`         (row 0 greedy, rows 1..7 T=1.0, top-p=1.0)
       - `Plain-PM_T1.2`         (row 0 greedy, rows 1..7 T=1.2, top-p=1.0)
       - `Plain-PM_T1.4_p0.95`   (row 0 greedy, rows 1..7 T=1.4, top-p=0.95)
       - `I3-Local_learned`      (row 0 greedy under argmax_z w_z; rows 1..7 z_i ~ p_phi(z|s_0), T=1.0)
       - `I3-Local_uniform`      (rows 0..7 z_i ~ Uniform(1..8), row 0 greedy under z_0, rows 1..7 T=1.0)
       - `I3-Local_locked1`      (all rows locked to z* = argmax_z w_z, row 0 greedy, rows 1..7 T=1.0)

  3. `--mode analyze`:
       Paired family-clustered bootstrap 95% CIs (`10,000` reps), exact two-sided McNemar, and
       Holm-Bonferroni across the 3 `Plain-PM` diversity controls + causal (`locked-1`, `uniform`)
       contrasts at BOTH `B = 32` and `T_wall = 20.0 s`.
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
from programme_i.persistence import EOS, PAD, SEP, UNK, ConditionedCharDecoder
from programme_i.run_pillar2_reversals import _reach_path
from programme_i.stage1_i3_run import I3PolicyRunner, train_i3
from programme_i.stage1_p1_train import (
    GOAL_MAX,
    TAC_MAX,
    _batchify_flat,
    _eval_dev_nll,
    _prepare_control_step_examples,
)
from programme_i.stats import holm_bonferroni, paired_family_bootstrap_ci

I3SingleMode = Literal["learned", "uniform", "locked1"]


def sample_next_token_top_p(
    logits: torch.Tensor,
    temp: float = 1.0,
    top_p: float = 1.0,
    greedy_row0: bool = True,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Sample next token per row with temperature + nucleus (top-p) filtering.

    Returns (next_tok, exact_unscaled_log_probs_row).
    Row 0 is strictly greedy under the unscaled model distribution when `greedy_row0=True`.
    """
    logp = torch.log_softmax(logits.float(), dim=-1)
    scaled = logits.float() / max(1e-6, float(temp))
    if top_p < 1.0:
        sorted_logits, sorted_idx = torch.sort(scaled, descending=True, dim=-1)
        sorted_probs = torch.softmax(sorted_logits, dim=-1)
        cum_probs = torch.cumsum(sorted_probs, dim=-1)
        # Keep tokens where cumulative probability BEFORE this token is < top_p (always keep rank 0)
        remove_mask = (cum_probs - sorted_probs) > top_p
        remove_mask[..., 0] = False
        sorted_logits = sorted_logits.masked_fill(remove_mask, float("-inf"))
        filtered_probs = torch.softmax(sorted_logits, dim=-1)
        sampled_sorted = torch.multinomial(filtered_probs, 1)
        nxt = sorted_idx.gather(-1, sampled_sorted).squeeze(-1)
    else:
        probs = torch.softmax(scaled, dim=-1)
        nxt = torch.multinomial(probs, 1).squeeze(-1)
    if greedy_row0:
        nxt = nxt.clone()
        nxt[0] = logp[0].argmax()
    return nxt, logp


def select_single_frontier_codes(
    prior_p: torch.Tensor,
    k: int,
    mode: I3SingleMode,
    rng: torch.Generator,
) -> List[int]:
    """Select K=8 latent code indices for a single-frontier expansion step."""
    num_codes = int(prior_p.numel())
    z_star = int(prior_p.argmax().item())
    if mode == "locked1":
        return [z_star] * k
    if mode == "learned":
        if k <= 1:
            return [z_star]
        drawn = torch.multinomial(prior_p, k - 1, replacement=True, generator=rng).tolist()
        return [z_star] + [int(x) for x in drawn]
    if mode == "uniform":
        unif = torch.full((num_codes,), 1.0 / num_codes, dtype=prior_p.dtype)
        drawn = torch.multinomial(unif, k, replacement=True, generator=rng).tolist()
        return [int(x) for x in drawn]
    raise ValueError(f"Unknown I3 single-frontier mode: {mode}")


def train_plain_pm(
    seed: int,
    train_trajs: List[Dict[str, Any]],
    dev_trajs: List[Dict[str, Any]],
    vocab: Dict[str, int],
    out_dir: Path,
    steps: int = 3000,
    trajs_per_step: int = 16,
    ffn: int = 1120,
    lr_peak: float = 3e-4,
    warmup: int = 300,
    eval_every: int = 300,
    device: str = "cuda",
) -> Dict[str, Any]:
    """Train parameter-matched Plain-PM decoder matching I3-Local's 3.40M param count & exact stream."""
    t0 = time.time()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    if device == "cuda":
        torch.cuda.manual_seed_all(seed)

    dev = torch.device(device)
    nv = len(vocab) + 4
    d, n_layers, n_heads, maxlen = 256, 4, 8, GOAL_MAX + TAC_MAX + 4
    model = ConditionedCharDecoder(nv, d=d, n_layers=n_layers, n_heads=n_heads, ffn=ffn, maxlen=maxlen).to(dev).train()
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=lr_peak, betas=(0.9, 0.95), weight_decay=0.01)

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

    best_dev = float("inf")
    total_sup_chars = 0
    max_gn = 0.0
    hist = []

    for st in range(1, steps + 1):
        if st <= warmup:
            lr = lr_peak * (st / warmup)
        else:
            prog = (st - warmup) / max(1, steps - warmup)
            lr = lr_peak * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog)))
        for pg in opt.param_groups:
            pg["lr"] = lr

        batch_trajs = _next_trajs(trajs_per_step)
        chunks = [batch_trajs[: trajs_per_step // 2], batch_trajs[trajs_per_step // 2 :]]
        opt.zero_grad(set_to_none=True)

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
                raise RuntimeError(f"Non-finite loss at step {st} Plain-PM seed={seed}")
            loss.backward()
            loss_val += float(loss.detach().item())

        gn = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item())
        if not math.isfinite(gn):
            raise RuntimeError(f"Non-finite grad_norm at step {st} Plain-PM seed={seed}")
        max_gn = max(max_gn, gn)
        opt.step()

        if st % eval_every == 0 or st == steps:
            dev_nll = _eval_dev_nll("P1-Plain", model, dev_trajs, vocab, dev)
            rec = {"step": st, "train_nll": round(loss_val, 4), "dev_nll": round(dev_nll, 4), "s": round(time.time() - t0, 1)}
            hist.append(rec)
            print(f"[Plain-PM s{seed}] step={st}/{steps} train={loss_val:.4f} dev={dev_nll:.4f} ({rec['s']}s)", flush=True)
            if dev_nll < best_dev:
                best_dev = dev_nll
                torch.save(model.state_dict(), out_dir / "best_weights.pt")

    torch.save(model.state_dict(), out_dir / "weights.pt")
    meta = {
        "arm": "Plain-PM",
        "seed": seed,
        "n_params": n_params,
        "arch": {"d": d, "n_layers": n_layers, "n_heads": n_heads, "ffn": ffn, "mem_dim": 0, "maxlen": maxlen},
        "steps": steps,
        "trajs_per_step": trajs_per_step,
        "total_sup_chars": total_sup_chars,
        "best_dev_nll": round(best_dev, 4),
        "final_dev_nll": hist[-1]["dev_nll"] if hist else None,
        "max_grad_norm": round(max_gn, 4),
        "train_s": round(time.time() - t0, 2),
        "history": hist,
    }
    (out_dir / "result.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


class PlainPMRunner:
    """Single-frontier inference wrapper for Plain-PM supporting temperature + top-p sampling."""

    def __init__(self, ckpt_dir: Path, device: str = "cuda", use_best: bool = True):
        self.ckpt_dir = Path(ckpt_dir)
        self.meta = json.loads((self.ckpt_dir / "result.json").read_text(encoding="utf-8"))
        self.vocab: Dict[str, int] = json.loads((self.ckpt_dir / "vocab.json").read_text(encoding="utf-8"))
        self.inv = {int(i): ch for ch, i in self.vocab.items()}
        nv = len(self.vocab) + 4
        arch = self.meta["arch"]
        self.dev = torch.device(device)
        self.decoder = ConditionedCharDecoder(
            nv, d=arch["d"], n_layers=arch["n_layers"], n_heads=arch["n_heads"],
            ffn=arch["ffn"], maxlen=arch["maxlen"],
        )
        wfile = self.ckpt_dir / ("best_weights.pt" if (use_best and (self.ckpt_dir / "best_weights.pt").is_file()) else "weights.pt")
        self.decoder.load_state_dict(torch.load(wfile, map_location="cpu", weights_only=False))
        self.decoder.to(self.dev).eval()
        for p in self.decoder.parameters():
            p.requires_grad_(False)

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
        sd = zlib.crc32(f"{sample_seed}|{file}|{decl}".encode("utf-8"))
        torch.manual_seed(sd)
        if self.dev.type == "cuda":
            torch.cuda.manual_seed_all(sd)
        g = state_text[-GOAL_MAX:] if len(state_text) > GOAL_MAX else state_text
        prompt = [self.vocab.get(ch, UNK) for ch in g] + [SEP]
        ids = torch.tensor([prompt] * k, dtype=torch.long, device=self.dev)

        lp = torch.zeros(k, dtype=torch.float32, device=self.dev)
        done = torch.zeros(k, dtype=torch.bool, device=self.dev)
        outs: List[torch.Tensor] = []
        use_amp = self.dev.type == "cuda"
        for _ in range(TAC_MAX):
            with torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=use_amp):
                logits = self.decoder(ids)[:, -1].float()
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


def eval_one_single_frontier(
    item: Dict[str, Any],
    pol: Any,
    is_i3: bool,
    i3_mode: I3SingleMode,
    temp: float,
    top_p: float,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    wall_budget_s: float = 20.0,
    max_lean_calls_cap: int = 128,
    diag_equal_calls: int = 32,
    k: int = 8,
    seed: int = 7331,
) -> Dict[str, Any]:
    """Single-frontier best-first search with exact T_wall=20s AND B=32 cold verification."""
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    rid = item["root_id"]
    fid = item["family_id"]
    target_text = item["target_text"]
    other_s = int(item.get("other_sorries", 0))

    with tempfile.TemporaryDirectory(prefix="pi_s2_2a1_", dir="/tmp/lvr-spongn/programme_i/stage2/runs") as wdir:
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

            # Start active search wall timer strictly after one-time elaboration
            t_search_start = time.perf_counter()
            t_policy = 0.0
            t_lean = 0.0

            code_rng = torch.Generator()
            code_rng.manual_seed(zlib.crc32(f"s2code|{seed}|{rid}".encode("utf-8")))
            prior_p = None
            if is_i3:
                tp0 = time.perf_counter()
                prior_p = pol.prior_probs(root_state, mode="learned")
                t_policy += time.perf_counter() - tp0

            ctr = itertools.count()
            heap: List[Tuple[float, int, List[Tuple[str, str]], str]] = [(0.0, next(ctr), [], root_state)]
            seen = {root_state}
            lean_calls = 0
            expansions = 0
            dup_pruned = 0
            tot_unique_cands = 0
            found_tactics: Optional[List[str]] = None
            found_at_calls: Optional[int] = None
            found_at_wall_s: Optional[float] = None
            infra_fault = False

            while heap and lean_calls < max_lean_calls_cap:
                if (time.perf_counter() - t_search_start) >= wall_budget_s:
                    break
                neg_sc, _, path, state = heapq.heappop(heap)
                expansions += 1
                heapq.heappush(heap, (neg_sc + 2.0, next(ctr), path, state))

                tl0 = time.perf_counter()
                ok_reach = _reach_path(drv, root_state, path)
                t_lean += time.perf_counter() - tl0
                if not ok_reach:
                    infra_fault = True
                    break

                tp0 = time.perf_counter()
                if is_i3:
                    codes = select_single_frontier_codes(prior_p, k, i3_mode, code_rng)
                    cands = pol.sample_with_codes(state, codes, temp=1.0, sample_seed=seed, file=rid, decl=f"e{expansions}")
                else:
                    cands = pol.sample(state, k=k, temp=temp, top_p=top_p, sample_seed=seed, file=rid, decl=f"e{expansions}")
                t_policy += time.perf_counter() - tp0
                tot_unique_cands += len(cands)

                for tac, lp in cands:
                    if lean_calls >= max_lean_calls_cap or (time.perf_counter() - t_search_start) >= wall_budget_s:
                        break
                    lean_calls += 1
                    tl0 = time.perf_counter()
                    st, goals = drv.tactic(tac)
                    t_lean += time.perf_counter() - tl0
                    if st is None:
                        infra_fault = True
                        break
                    if st == "C":
                        found_tactics = [t for t, _ in path] + [tac]
                        found_at_calls = lean_calls
                        found_at_wall_s = time.perf_counter() - t_search_start
                        break
                    if st == "O":
                        nxt = "\n".join(goals)
                        if nxt not in seen:
                            seen.add(nxt)
                            heapq.heappush(heap, (neg_sc - lp, next(ctr), path + [(tac, nxt)], nxt))
                        else:
                            dup_pruned += 1
                        tl0 = time.perf_counter()
                        u_st, _ = drv.undo()
                        if u_st != "O" and not _reach_path(drv, root_state, path):
                            infra_fault = True
                        t_lean += time.perf_counter() - tl0
                        if infra_fault:
                            break
                if found_tactics is not None or infra_fault:
                    break

            active_wall_s = time.perf_counter() - t_search_start
            drv.end(timeout=10.0)

            cold_ver = False
            if found_tactics is not None and not infra_fault:
                ts = search_mod.TheoremSearch(None, str(lean_repo), str(toolchain_bin), wdir, "ver")
                ver_ok, _, _, _ = ts._verify(target_text, found_tactics, other_s)
                cold_ver = bool(ver_ok)

            return {
                "root_id": rid,
                "family_id": fid,
                "config": item.get("config", ""),
                "n_actions": int(item["n_actions"]),
                "infra_fault": infra_fault,
                "cold_verified": cold_ver,
                "cold_verified_at_wall": bool(cold_ver and found_at_wall_s is not None and found_at_wall_s <= wall_budget_s),
                "cold_verified_at_b32": bool(cold_ver and found_at_calls is not None and found_at_calls <= diag_equal_calls),
                "lean_calls": lean_calls,
                "expansions": expansions,
                "mean_unique_cands": round(tot_unique_cands / max(1, expansions), 3),
                "duplicate_pruned": dup_pruned,
                "active_wall_s": round(active_wall_s, 4),
                "policy_s": round(t_policy, 4),
                "lean_s": round(t_lean, 4),
            }
        finally:
            drv.close()


def analyze_track2a1(eval_dir: Path, seeds: List[int], agg_out: Path) -> None:
    arms = [
        "Plain-PM_T1.0",
        "Plain-PM_T1.2",
        "Plain-PM_T1.4_p0.95",
        "I3-Local_learned",
        "I3-Local_uniform",
        "I3-Local_locked1",
    ]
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

    primary_defs = [
        ("I3-Local_learned_vs_Plain-PM_T1.0", "I3-Local_learned", "Plain-PM_T1.0"),
        ("I3-Local_learned_vs_Plain-PM_T1.2", "I3-Local_learned", "Plain-PM_T1.2"),
        ("I3-Local_learned_vs_Plain-PM_T1.4_p0.95", "I3-Local_learned", "Plain-PM_T1.4_p0.95"),
    ]
    causal_defs = [
        ("I3-Local_learned_vs_locked1", "I3-Local_learned", "I3-Local_locked1"),
        ("I3-Local_learned_vs_uniform", "I3-Local_learned", "I3-Local_uniform"),
        ("I3-Local_uniform_vs_locked1", "I3-Local_uniform", "I3-Local_locked1"),
        ("I3-Local_uniform_vs_Plain-PM_T1.0", "I3-Local_uniform", "Plain-PM_T1.0"),
    ]

    b32_primary = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_b32")) for k, a, b in primary_defs}
    wall_primary = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_wall")) for k, a, b in primary_defs}
    for d_map in (b32_primary, wall_primary):
        hp_map = holm_bonferroni({k: float(v["mcnemar_p"]) for k, v in d_map.items()})
        for k, hp in hp_map.items():
            d_map[k]["holm_p"] = round(hp, 6)

    b32_causal = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_b32")) for k, a, b in causal_defs}
    wall_causal = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_wall")) for k, a, b in causal_defs}

    out = {
        "arms": summary,
        "b32_primary": b32_primary,
        "wall_primary": wall_primary,
        "b32_causal": b32_causal,
        "wall_causal": wall_causal,
    }
    agg_out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 2 Track 2A-1 Runner (Single-Frontier I3-Local Confirmation)")
    ap.add_argument("--mode", choices=["train", "eval", "analyze"], required=True)
    ap.add_argument("--p1-data-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1"))
    ap.add_argument("--test-panel", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/data/s2_test_512.jsonl"))
    ap.add_argument("--ckpt-root", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/ckpts"))
    ap.add_argument("--ckpt-dir", type=Path)
    ap.add_argument("--is-i3", action="store_true")
    ap.add_argument("--i3-mode", choices=["learned", "uniform", "locked1"], default="learned")
    ap.add_argument("--temp", type=float, default=1.0)
    ap.add_argument("--top-p", type=float, default=1.0)
    ap.add_argument("--seeds", default="11,22,33")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--ffn", type=int, default=1120)
    ap.add_argument("--skip-i3-s33", action="store_true")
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
    ap.add_argument("--eval-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/runs/track2a1_eval"))
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/runs/track2a1_agg.json"))
    args = ap.parse_args()

    if args.mode == "train":
        train_trajs = [json.loads(l) for l in (args.p1_data_dir / "p1_train.jsonl").open("r", encoding="utf-8") if l.strip()]
        dev_trajs = [json.loads(l) for l in (args.p1_data_dir / "p1_dev_256.jsonl").open("r", encoding="utf-8") if l.strip()]
        vocab = json.loads((args.p1_data_dir / "vocab.json").read_text(encoding="utf-8"))
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        recs = []
        for sd in seeds:
            out_dir = args.ckpt_root / f"Plain-PM_s{sd}"
            if (out_dir / "best_weights.pt").is_file() and (out_dir / "result.json").is_file():
                print(f"[Plain-PM s{sd}] already trained, skipping", flush=True)
                recs.append(json.loads((out_dir / "result.json").read_text(encoding="utf-8")))
            else:
                recs.append(train_plain_pm(sd, train_trajs, dev_trajs, vocab, out_dir, steps=args.steps, ffn=args.ffn))
        if not args.skip_i3_s33:
            i3_dir = args.ckpt_root / "I3-local_s33"
            if (i3_dir / "best_weights.pt").is_file() and (i3_dir / "result.json").is_file():
                print("[I3-local s33] already trained, skipping", flush=True)
                recs.append(json.loads((i3_dir / "result.json").read_text(encoding="utf-8")))
            else:
                recs.append(train_i3("local", 33, train_trajs, dev_trajs, vocab, i3_dir, steps=args.steps))
        args.agg_out.parent.mkdir(parents=True, exist_ok=True)
        args.agg_out.write_text(json.dumps({"runs": recs}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"runs": recs}, indent=2))
        return

    if args.mode == "analyze":
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        analyze_track2a1(args.eval_dir, seeds, args.agg_out)
        return

    verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    all_items = [json.loads(l) for l in args.test_panel.open("r", encoding="utf-8") if l.strip()]
    pol: Any = I3PolicyRunner(args.ckpt_dir, device="cuda") if args.is_i3 else PlainPMRunner(args.ckpt_dir, device="cuda")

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
