#!/usr/bin/env python3
"""Stage 1 Pillar 1 Equal-Wall-Time Evaluator, Causal Interventions & Statistical Analysis.

Evaluates P1-Plain, P1-Root, P1-History, and P1-GRU on `P1-Test` (`512` cold-verified families:
`384` in `>= 4` actions [primary multistep stratum] + `128` in `2-3` actions):
  - Primary fairness budget: equal active search wall time (`T_wall = 20.0 s` per theorem,
    excluding one-time Lean file elaboration startup, charging policy forward pass, memory/history
    updates, sampling, Lean REPL calls, and navigation).
  - Secondary diagnostic: equal-expansion solve status (`<= 32` Lean calls) recorded simultaneously,
    plus full timing & duplicate-pruning breakdown.
  - Mandatory causal mechanism checks on P1-GRU (`--intervention none|reset|freeze|exchange`).
  - Independent cold full-file verification required for every claimed solve.
"""
from __future__ import annotations

import argparse
import heapq
import itertools
import json
import os
import tempfile
import time
import zlib
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

import torch

from programme_i.branch_search import BranchMemoryManager
from programme_i.census_replay import detect_focus_change
from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    has_forbidden_tactic,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.explicit_history import ControlMode
from programme_i.memory import PersistentMemoryPolicy, StepFeedback
from programme_i.persistence import EOS, PAD, SEP, UNK, ConditionedCharDecoder
from programme_i.run_pillar2_reversals import _reach_path
from programme_i.stage1_p1_train import ACT_ENC_MAX, GOAL_MAX, STATE_ENC_MAX, TAC_MAX, _enc_text
from programme_i.stats import holm_bonferroni, paired_family_bootstrap_ci

Intervention = Literal["none", "reset", "freeze", "exchange"]


class P1PolicyRunner:
    """Unified inference wrapper for all 4 Pillar 1 ~5M D4 arms."""

    def __init__(self, ckpt_dir: Path, device: str = "cuda", use_best: bool = True):
        self.ckpt_dir = Path(ckpt_dir)
        self.meta = json.loads((self.ckpt_dir / "result.json").read_text(encoding="utf-8"))
        self.arm: str = self.meta["arm"]
        self.vocab: Dict[str, int] = json.loads((self.ckpt_dir / "vocab.json").read_text(encoding="utf-8"))
        self.inv = {int(i): ch for ch, i in self.vocab.items()}
        nv = len(self.vocab) + 4
        arch = self.meta["arch"]
        self.dev = torch.device(device)
        if self.arm == "P1-GRU":
            self.model: torch.nn.Module = PersistentMemoryPolicy(
                nv, d=arch["d"], n_layers=arch["n_layers"], n_heads=arch["n_heads"],
                ffn=arch["ffn"], mem_dim=arch["mem_dim"], maxlen=arch["maxlen"],
            )
            self.decoder = self.model.decoder
            self.memory_module = self.model.memory
        else:
            self.model = ConditionedCharDecoder(
                nv, d=arch["d"], n_layers=arch["n_layers"], n_heads=arch["n_heads"],
                ffn=arch["ffn"], maxlen=arch["maxlen"],
            )
            self.decoder = self.model
            self.memory_module = None
        wfile = self.ckpt_dir / ("best_weights.pt" if (use_best and (self.ckpt_dir / "best_weights.pt").is_file()) else "weights.pt")
        self.model.load_state_dict(torch.load(wfile, map_location="cpu", weights_only=False))
        self.model.to(self.dev).eval()
        for p in self.model.parameters():
            p.requires_grad_(False)

    @torch.no_grad()
    def sample(
        self,
        prompt_text: str,
        memory_vec: Optional[torch.Tensor],
        k: int = 8,
        temp: float = 1.0,
        sample_seed: int = 7331,
        file: str = "",
        decl: str = "",
    ) -> List[Tuple[str, float]]:
        sd = zlib.crc32(f"{sample_seed}|{file}|{decl}".encode("utf-8"))
        torch.manual_seed(sd)
        if self.dev.type == "cuda":
            torch.cuda.manual_seed_all(sd)
        g = prompt_text[-GOAL_MAX:] if len(prompt_text) > GOAL_MAX else prompt_text
        prompt = [self.vocab.get(ch, UNK) for ch in g] + [SEP]
        ids = torch.tensor([prompt] * k, dtype=torch.long, device=self.dev)
        cond = None
        if self.memory_module is not None and memory_vec is not None:
            cond = self.memory_module.conditioning(memory_vec.to(self.dev).unsqueeze(0)).expand(k, -1)

        lp = torch.zeros(k, dtype=torch.float32, device=self.dev)
        done = torch.zeros(k, dtype=torch.bool, device=self.dev)
        outs: List[torch.Tensor] = []
        use_amp = self.dev.type == "cuda"
        for _ in range(TAC_MAX):
            with torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=use_amp):
                logits = self.decoder(ids, cond=cond)[:, -1].float()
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


def eval_one_p1_theorem(
    item: Dict[str, Any],
    donor_item: Optional[Dict[str, Any]],
    pol: P1PolicyRunner,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    wall_budget_s: float = 20.0,
    max_lean_calls_cap: int = 128,
    diag_equal_calls: int = 32,
    k: int = 8,
    seed: int = 7331,
    intervention: Intervention = "none",
) -> Dict[str, Any]:
    """Run equal-wall-time best-first search with frozen `state_only` dedup and cold verification."""
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    rid = item["root_id"]
    fid = item["family_id"]
    target_text = item["target_text"]
    other_s = int(item.get("other_sorries", 0))
    mode_map: Dict[str, ControlMode] = {
        "P1-Plain": "state_only",
        "P1-Root": "root_plus_state",
        "P1-History": "explicit_history",
        "P1-GRU": "state_only",
    }
    ctrl_mode = mode_map[pol.arm]

    mgr = BranchMemoryManager(
        memory_module=pol.memory_module,
        encode_state=lambda s: torch.tensor(_enc_text(s, pol.vocab, STATE_ENC_MAX, from_end=True), dtype=torch.long),
        encode_action=lambda a: torch.tensor(_enc_text(a, pol.vocab, ACT_ENC_MAX, from_end=False), dtype=torch.long),
        dedup_policy="state_only",
        device=pol.dev,
    )

    # Pre-compute donor memory snapshots by depth for `exchange` intervention
    donor_mems: Dict[int, torch.Tensor] = {}
    if intervention == "exchange" and pol.memory_module is not None and donor_item is not None:
        d_mgr = BranchMemoryManager(
            memory_module=pol.memory_module,
            encode_state=mgr.encode_state,
            encode_action=mgr.encode_action,
            dedup_policy="state_only",
            device=pol.dev,
        )
        d_node = d_mgr.init_root(donor_item["root_state"])
        if d_node.memory is not None:
            donor_mems[0] = d_node.memory
        for depth_i, tr in enumerate(donor_item.get("transitions", []), start=1):
            if tr.get("closed") or not tr.get("s_next"):
                break
            fb = StepFeedback(True, int(tr["n_goals_before"]), int(tr["n_goals_after"]), bool(tr["focus_changed"]), False)
            nxt_d = d_mgr.expand_accepted_child(d_node, tr["a_t"], tr["s_next"], fb, check_dedup=False)
            if nxt_d is None or nxt_d.memory is None:
                break
            donor_mems[depth_i] = nxt_d.memory
            d_node = nxt_d

    with tempfile.TemporaryDirectory(prefix="pi_p1ev_", dir="/tmp/lvr-spongn/programme_i/stage1/runs") as wdir:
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

            # Start active search wall-clock timer AFTER one-time file elaboration startup
            t_search_start = time.perf_counter()
            t_mem_hist = 0.0
            t_policy = 0.0
            t_lean = 0.0

            tm0 = time.perf_counter()
            root_node = mgr.init_root(root_state, open_obligations=init_goals)
            if intervention == "freeze":
                root_node = mgr.with_frozen_memory(root_node, frozen=True)
            t_mem_hist += time.perf_counter() - tm0

            ctr = itertools.count()
            # priority = -logprob_sum (min-heap); re-expansion penalty +2.0
            heap: List[Tuple[float, int, int]] = [(0.0, next(ctr), root_node.node_id)]
            lean_calls = 0
            expansions = 0
            found_tactics: Optional[List[str]] = None
            found_at_calls: Optional[int] = None
            found_at_wall_s: Optional[float] = None
            infra_fault = False

            while heap and lean_calls < max_lean_calls_cap:
                if (time.perf_counter() - t_search_start) >= wall_budget_s:
                    break
                pri, _, nid = heapq.heappop(heap)
                node = mgr.get_node(nid)
                expansions += 1
                # Push back with +2.0 re-expansion penalty (matches pinned S3 search)
                heapq.heappush(heap, (pri + 2.0, next(ctr), nid))

                tl0 = time.perf_counter()
                ok_reach = _reach_path(drv, root_state, node.path)
                t_lean += time.perf_counter() - tl0
                if not ok_reach:
                    infra_fault = True
                    break

                tm0 = time.perf_counter()
                prompt_text = mgr.format_policy_input(node, mode=ctrl_mode, goal_max=GOAL_MAX, max_history_steps=4)
                mem_vec = node.memory
                if mem_vec is not None:
                    if intervention == "reset" and node.depth >= 1:
                        mem_vec = mgr.with_reset_memory(node, reset_to="root").memory
                    elif intervention == "exchange" and donor_mems:
                        d_key = min(node.depth, max(donor_mems.keys()))
                        mem_vec = donor_mems[d_key]
                t_mem_hist += time.perf_counter() - tm0

                tp0 = time.perf_counter()
                cands = pol.sample(prompt_text, mem_vec, k=k, temp=1.0, sample_seed=seed, file=rid, decl=f"e{expansions}")
                t_policy += time.perf_counter() - tp0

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
                        found_tactics = [t for t, _ in node.path] + [tac]
                        found_at_calls = lean_calls
                        found_at_wall_s = time.perf_counter() - t_search_start
                        break
                    if st == "O":
                        nxt_state = "\n".join(goals)
                        tm0 = time.perf_counter()
                        fb = StepFeedback(
                            accepted=True,
                            n_goals_before=len(node.open_obligations),
                            n_goals_after=len(goals),
                            focus_changed=detect_focus_change(node.state_text, nxt_state),
                            closed=False,
                        )
                        child = mgr.expand_accepted_child(
                            node, tac, nxt_state, fb, step_logprob=lp, open_obligations=goals, check_dedup=True
                        )
                        t_mem_hist += time.perf_counter() - tm0
                        if child is not None:
                            heapq.heappush(heap, (-child.logprob_sum, next(ctr), child.node_id))
                        tl0 = time.perf_counter()
                        u_st, _ = drv.undo()
                        if u_st != "O":
                            if not _reach_path(drv, root_state, node.path):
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
                "duplicate_pruned": mgr.duplicate_pruned,
                "active_wall_s": round(active_wall_s, 4),
                "policy_s": round(t_policy, 4),
                "mem_hist_s": round(t_mem_hist, 4),
                "lean_s": round(t_lean, 4),
            }
        finally:
            drv.close()


def analyze_pillar1(eval_dir: Path, seeds: List[int], agg_out: Path) -> None:
    arms = ["P1-Plain", "P1-Root", "P1-History", "P1-GRU"]
    interventions = ["P1-GRU_reset", "P1-GRU_freeze", "P1-GRU_exchange"]
    maps: Dict[Tuple[str, int], Dict[str, Dict[str, Any]]] = {}
    for name in arms + interventions:
        for sd in seeds:
            p = eval_dir / f"{name}_s{sd}.jsonl"
            if p.is_file():
                maps[(name, sd)] = {json.loads(l)["root_id"]: json.loads(l) for l in p.open("r", encoding="utf-8") if l.strip()}

    def _summarize(name: str) -> Optional[Dict[str, Any]]:
        rows = []
        for sd in seeds:
            if (name, sd) in maps:
                rows.extend(maps[(name, sd)].values())
        if not rows:
            return None
        clean = [r for r in rows if not r.get("infra_fault")]
        ge4 = [r for r in clean if int(r["n_actions"]) >= 4]
        n_all = len(clean)
        n_ge4 = len(ge4)
        return {
            "clean_all": n_all,
            "infra_all": len(rows) - n_all,
            "ver_wall_all": sum(1 for r in clean if r.get("cold_verified_at_wall")),
            "ver_wall_all_pct": round(100.0 * sum(1 for r in clean if r.get("cold_verified_at_wall")) / max(1, n_all), 3),
            "clean_ge4": n_ge4,
            "ver_wall_ge4": sum(1 for r in ge4 if r.get("cold_verified_at_wall")),
            "ver_wall_ge4_pct": round(100.0 * sum(1 for r in ge4 if r.get("cold_verified_at_wall")) / max(1, n_ge4), 3),
            "ver_b32_ge4": sum(1 for r in ge4 if r.get("cold_verified_at_b32")),
            "ver_b32_ge4_pct": round(100.0 * sum(1 for r in ge4 if r.get("cold_verified_at_b32")) / max(1, n_ge4), 3),
            "mean_lean_calls": round(sum(r.get("lean_calls", 0) for r in clean) / max(1, n_all), 2),
            "mean_policy_s": round(sum(r.get("policy_s", 0.0) for r in clean) / max(1, n_all), 3),
            "mean_mem_hist_s": round(sum(r.get("mem_hist_s", 0.0) for r in clean) / max(1, n_all), 4),
            "mean_lean_s": round(sum(r.get("lean_s", 0.0) for r in clean) / max(1, n_all), 3),
            "mean_dup_pruned": round(sum(r.get("duplicate_pruned", 0) for r in clean) / max(1, n_all), 2),
        }

    def _pairs(a: str, b: str, field: str, ge4_only: bool) -> List[Tuple[str, bool, bool]]:
        out = []
        for sd in seeds:
            ma, mb = maps.get((a, sd), {}), maps.get((b, sd), {})
            for rid in sorted(set(ma) & set(mb)):
                ra, rb = ma[rid], mb[rid]
                if ra.get("infra_fault") or rb.get("infra_fault"):
                    continue
                if ge4_only and int(ra["n_actions"]) < 4:
                    continue
                out.append((ra["family_id"], bool(ra.get(field)), bool(rb.get(field))))
        return out

    primary_defs = [
        ("P1-GRU_vs_P1-Plain", "P1-GRU", "P1-Plain"),
        ("P1-History_vs_P1-Plain", "P1-History", "P1-Plain"),
        ("P1-GRU_vs_P1-History", "P1-GRU", "P1-History"),
    ]
    primary_ge4 = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_wall", True)) for k, a, b in primary_defs}
    holm = holm_bonferroni({k: float(v["mcnemar_p"]) for k, v in primary_ge4.items()})
    for k, hp in holm.items():
        primary_ge4[k]["holm_p"] = round(hp, 6)

    all_goals = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_wall", False)) for k, a, b in primary_defs}
    b32_ge4 = {k: paired_family_bootstrap_ci(_pairs(a, b, "cold_verified_at_b32", True)) for k, a, b in primary_defs}
    root_contrasts = {
        "P1-Root_vs_P1-Plain_ge4": paired_family_bootstrap_ci(_pairs("P1-Root", "P1-Plain", "cold_verified_at_wall", True)),
        "P1-History_vs_P1-Root_ge4": paired_family_bootstrap_ci(_pairs("P1-History", "P1-Root", "cold_verified_at_wall", True)),
        "P1-GRU_vs_P1-Root_ge4": paired_family_bootstrap_ci(_pairs("P1-GRU", "P1-Root", "cold_verified_at_wall", True)),
    }
    int_contrasts = {}
    for iv in interventions:
        if any((iv, sd) in maps for sd in seeds):
            int_contrasts[f"{iv}_vs_P1-GRU_ge4"] = paired_family_bootstrap_ci(_pairs(iv, "P1-GRU", "cold_verified_at_wall", True))

    summary = {k: v for k in arms + interventions if (v := _summarize(k)) is not None}
    out = {
        "arms": summary,
        "primary_ge4_wall_contrasts": primary_ge4,
        "all_goals_wall_contrasts": all_goals,
        "secondary_ge4_b32_contrasts": b32_ge4,
        "root_contrasts": root_contrasts,
        "intervention_contrasts": int_contrasts,
    }
    agg_out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 Pillar 1 Equal-Wall-Time Evaluator & Analyzer")
    ap.add_argument("--mode", choices=["eval", "analyze"], required=True)
    ap.add_argument("--test-panel", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1/p1_test_512.jsonl"))
    ap.add_argument("--ckpt-dir", type=Path)
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--wall-s", type=float, default=20.0)
    ap.add_argument("--max-calls", type=int, default=128)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--seed", type=int, default=7331)
    ap.add_argument("--intervention", choices=["none", "reset", "freeze", "exchange"], default="none")
    ap.add_argument("--ge4-only", action="store_true")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--items-out", type=Path)
    ap.add_argument("--eval-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/p1_eval"))
    ap.add_argument("--seeds", default="11,22")
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/p1_eval_agg.json"))
    args = ap.parse_args()

    if args.mode == "analyze":
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        analyze_pillar1(args.eval_dir, seeds, args.agg_out)
        return

    verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    all_items = [json.loads(l) for l in args.test_panel.open("r", encoding="utf-8") if l.strip()]
    if args.ge4_only:
        all_items = [x for x in all_items if int(x["n_actions"]) >= 4]
    pol = P1PolicyRunner(args.ckpt_dir, device=args.device)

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
            donor = all_items[(idx + 1) % len(all_items)] if args.intervention == "exchange" else None
            rec = eval_one_p1_theorem(
                it, donor, pol, args.driver_body, args.lean_repo, args.toolchain_bin,
                wall_budget_s=args.wall_s, max_lean_calls_cap=args.max_calls, k=args.k,
                seed=args.seed, intervention=args.intervention,  # type: ignore[arg-type]
            )
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()
    os.chmod(args.items_out, 0o600)


if __name__ == "__main__":
    main()
