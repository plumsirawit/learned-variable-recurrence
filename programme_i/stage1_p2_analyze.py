#!/usr/bin/env python3
"""Stage 1 Pillar 2 End-to-End Search Evaluator & Full Statistical Analysis (Primary + Secondary Endpoints).

Supports:
  1. `--mode e2e`: Run full student best-first search (`B = 32` Lean calls, `k = 8`, seed `7331`)
     on `P2-Test` (`512` unseen families) for a given student checkpoint (sharded, resume-safe).
  2. `--mode analyze`: Compute exact preregistered Pillar 2 statistics across `P0`, `R0`,
     `EI-Uniform`, `EI-DiffMatched`, and `EI-Reversal` (pooled across seeds 11 & 22):
       - Primary endpoint: Teacher-removed first-choice continuation solve rate (`1,024` paired trials)
       - Primary contrasts: `EI-Reversal - EI-Uniform`, `EI-Reversal - EI-DiffMatched` (plus vs `P0` & `R0`)
       - 95% family-clustered bootstrap CIs (`10,000` replicates), exact two-sided McNemar `p`,
         and Holm-Bonferroni adjusted `p` across the 2 primary contrasts
       - Secondary endpoints: one-shot greedy solves, first-action applicability, length breakdown (`2-3` vs `4+`),
         per-seed breakdown, and end-to-end search solves (`B = 32`) when available.
"""
from __future__ import annotations

import argparse
import heapq
import itertools
import json
import os
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.policy_sampler import FrozenTacGenPolicy
from programme_i.run_pillar2_reversals import _reach_path
from programme_i.stats import holm_bonferroni, paired_family_bootstrap_ci


def eval_root_e2e_search(
    root: Dict[str, Any],
    pol: FrozenTacGenPolicy,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    max_lean_calls: int = 32,
    k: int = 8,
    seed: int = 7331,
) -> Dict[str, Any]:
    """Full student best-first search (`<= max_lean_calls` Lean calls, `k` samples/expansion, cold-verified)."""
    t0 = time.time()
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    rid = root["root_id"]
    fid = root["family_id"]
    target_text = root["target_text"]
    other_s = int(root.get("other_sorries", 0))

    with tempfile.TemporaryDirectory(prefix="pi_p2e2e_", dir="/tmp/lvr-spongn/programme_i/stage1/runs") as wdir:
        os.chmod(wdir, 0o700)
        cmd_fifo = os.path.join(wdir, "cmd.fifo")
        resp_fifo = os.path.join(wdir, "resp.fifo")
        tfile = os.path.join(wdir, "target.lean")
        errlog = os.path.join(wdir, "stderr.log")
        try:
            info = mktemp_mod.write_temp(tfile, target_text, cmd_fifo, resp_fifo)
        except Exception:
            return {
                "root_id": rid, "family_id": fid, "reference_n_actions": root.get("reference_n_actions", 0),
                "infra_fault": True, "cold_verified": False, "lean_calls": 0, "elapsed_s": round(time.time() - t0, 3),
            }
        other_s = int(info.get("other_sorries_kept", other_s))
        drv = driver_py_mod.Driver(
            str(lean_repo), str(toolchain_bin), tfile, cmd_fifo, resp_fifo, tac_timeout=10.0, stderr_path=errlog
        )
        try:
            drv.start()
            init_goals = drv.initial(timeout=150.0)
            if init_goals is None:
                return {
                    "root_id": rid, "family_id": fid, "reference_n_actions": root.get("reference_n_actions", 0),
                    "infra_fault": True, "cold_verified": False, "lean_calls": 0, "elapsed_s": round(time.time() - t0, 3),
                }
            root_state = "\n".join(init_goals)
            ctr = itertools.count()
            heap: List[Tuple[float, int, List[Tuple[str, str]], str]] = []
            heapq.heappush(heap, (0.0, next(ctr), [], root_state))
            seen = {root_state}
            lean_calls = 0
            found_tactics: Optional[List[str]] = None
            infra_fault = False

            while heap and lean_calls < max_lean_calls:
                neg_sc, _, path, state = heapq.heappop(heap)
                if not _reach_path(drv, root_state, path):
                    infra_fault = True
                    break
                cands = pol.sample(state, k=k, temp=1.0, sample_seed=seed, file=rid, decl=f"e{lean_calls}")
                for tac, lp in cands:
                    if lean_calls >= max_lean_calls:
                        break
                    lean_calls += 1
                    st, goals = drv.tactic(tac)
                    if st is None:
                        infra_fault = True
                        break
                    if st == "C":
                        found_tactics = [t for t, _ in path] + [tac]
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
                "reference_n_actions": root.get("reference_n_actions", 0),
                "infra_fault": infra_fault,
                "cold_verified": cold_ver,
                "lean_calls": lean_calls,
                "elapsed_s": round(time.time() - t0, 3),
            }
        finally:
            drv.close()


def _load_eval_map(path: Path) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for line in path.open("r", encoding="utf-8"):
        if line.strip():
            d = json.loads(line)
            out[d["root_id"]] = d
    return out


def analyze_pillar2(eval_dir: Path, seeds: List[int], agg_out: Path) -> None:
    arms = ["P0", "R0", "EI-Uniform", "EI-DiffMatched", "EI-Reversal"]
    fc_maps: Dict[Tuple[str, int], Dict[str, Dict[str, Any]]] = {}
    e2e_maps: Dict[Tuple[str, int], Dict[str, Dict[str, Any]]] = {}

    p0_fc = _load_eval_map(eval_dir / "fc_P0.jsonl")
    p0_e2e_path = eval_dir / "e2e_P0.jsonl"
    p0_e2e = _load_eval_map(p0_e2e_path) if p0_e2e_path.is_file() else {}

    for sd in seeds:
        fc_maps[("P0", sd)] = p0_fc
        if p0_e2e:
            e2e_maps[("P0", sd)] = p0_e2e
        for arm in arms[1:]:
            p_fc = eval_dir / f"fc_{arm}_s{sd}.jsonl"
            if p_fc.is_file():
                fc_maps[(arm, sd)] = _load_eval_map(p_fc)
            p_e2e = eval_dir / f"e2e_{arm}_s{sd}.jsonl"
            if p_e2e.is_file():
                e2e_maps[(arm, sd)] = _load_eval_map(p_e2e)

    # Summarize each arm pooled across seeds + per seed
    arm_summary: Dict[str, Any] = {}
    for arm in arms:
        per_seed = {}
        tot_n = tot_clean = tot_app = tot_1shot = tot_fc = tot_23_n = tot_23_fc = tot_4p_n = tot_4p_fc = 0
        tot_e2e_n = tot_e2e_ver = 0
        for sd in seeds:
            m = fc_maps.get((arm, sd), {})
            clean = [r for r in m.values() if not r.get("infra_fault")]
            n_c = len(clean)
            n_app = sum(1 for r in clean if r.get("first_applicable"))
            n_1s = sum(1 for r in clean if r.get("one_shot_verified"))
            n_fc = sum(1 for r in clean if r.get("first_choice_verified"))
            s23 = [r for r in clean if int(r.get("reference_n_actions", 2)) <= 3]
            s4p = [r for r in clean if int(r.get("reference_n_actions", 2)) >= 4]
            per_seed[str(sd)] = {
                "clean": n_c,
                "infra": len(m) - n_c,
                "first_applicable": n_app,
                "applicable_pct": round(100.0 * n_app / n_c, 2) if n_c else 0.0,
                "one_shot_verified": n_1s,
                "one_shot_pct": round(100.0 * n_1s / n_c, 2) if n_c else 0.0,
                "first_choice_verified": n_fc,
                "first_choice_pct": round(100.0 * n_fc / n_c, 2) if n_c else 0.0,
            }
            tot_n += len(m)
            tot_clean += n_c
            tot_app += n_app
            tot_1shot += n_1s
            tot_fc += n_fc
            tot_23_n += len(s23)
            tot_23_fc += sum(1 for r in s23 if r.get("first_choice_verified"))
            tot_4p_n += len(s4p)
            tot_4p_fc += sum(1 for r in s4p if r.get("first_choice_verified"))

            em = e2e_maps.get((arm, sd), {})
            if em:
                ec = [r for r in em.values() if not r.get("infra_fault")]
                tot_e2e_n += len(ec)
                tot_e2e_ver += sum(1 for r in ec if r.get("cold_verified"))

        arm_summary[arm] = {
            "pooled_total": tot_n,
            "pooled_clean": tot_clean,
            "pooled_infra": tot_n - tot_clean,
            "first_applicable": tot_app,
            "applicable_pct": round(100.0 * tot_app / tot_clean, 3) if tot_clean else 0.0,
            "one_shot_verified": tot_1shot,
            "one_shot_pct": round(100.0 * tot_1shot / tot_clean, 3) if tot_clean else 0.0,
            "first_choice_verified": tot_fc,
            "first_choice_pct": round(100.0 * tot_fc / tot_clean, 3) if tot_clean else 0.0,
            "stratum_2_3_pct": round(100.0 * tot_23_fc / tot_23_n, 3) if tot_23_n else 0.0,
            "stratum_4p_pct": round(100.0 * tot_4p_fc / tot_4p_n, 3) if tot_4p_n else 0.0,
            "e2e_clean": tot_e2e_n,
            "e2e_verified": tot_e2e_ver,
            "e2e_pct": round(100.0 * tot_e2e_ver / tot_e2e_n, 3) if tot_e2e_n else None,
            "per_seed": per_seed,
        }

    # Paired contrasts (primary + secondary)
    def _build_pairs(maps: Dict[Tuple[str, int], Dict[str, Dict[str, Any]]], arm_a: str, arm_b: str, field: str) -> List[Tuple[str, bool, bool]]:
        pairs = []
        for sd in seeds:
            ma = maps.get((arm_a, sd), {})
            mb = maps.get((arm_b, sd), {})
            common = sorted(set(ma.keys()) & set(mb.keys()))
            for rid in common:
                ra, rb = ma[rid], mb[rid]
                if ra.get("infra_fault") or rb.get("infra_fault"):
                    continue
                pairs.append((ra["family_id"], bool(ra.get(field)), bool(rb.get(field))))
        return pairs

    primary_defs = [
        ("EI-Reversal_vs_EI-Uniform", "EI-Reversal", "EI-Uniform"),
        ("EI-Reversal_vs_EI-DiffMatched", "EI-Reversal", "EI-DiffMatched"),
    ]
    secondary_defs = [
        ("EI-Reversal_vs_P0", "EI-Reversal", "P0"),
        ("EI-Reversal_vs_R0", "EI-Reversal", "R0"),
        ("EI-Uniform_vs_P0", "EI-Uniform", "P0"),
        ("EI-Uniform_vs_R0", "EI-Uniform", "R0"),
        ("EI-DiffMatched_vs_P0", "EI-DiffMatched", "P0"),
        ("R0_vs_P0", "R0", "P0"),
    ]

    primary_contrasts = {}
    for name, a, b in primary_defs:
        primary_contrasts[name] = paired_family_bootstrap_ci(_build_pairs(fc_maps, a, b, "first_choice_verified"))
    holm = holm_bonferroni({k: float(v["mcnemar_p"]) for k, v in primary_contrasts.items()})
    for k, adj_p in holm.items():
        primary_contrasts[k]["holm_p"] = round(adj_p, 6)

    secondary_contrasts = {}
    for name, a, b in secondary_defs:
        secondary_contrasts[name] = paired_family_bootstrap_ci(_build_pairs(fc_maps, a, b, "first_choice_verified"))

    e2e_contrasts = {}
    if e2e_maps:
        for name, a, b in primary_defs + [("EI-Reversal_vs_P0", "EI-Reversal", "P0"), ("EI-Uniform_vs_P0", "EI-Uniform", "P0")]:
            e2e_contrasts[name] = paired_family_bootstrap_ci(_build_pairs(e2e_maps, a, b, "cold_verified"))

    # Apply preregistered verdict rule (+2.0 pp lift, 95% CI lower > 0, Holm p < 0.05 on BOTH primary contrasts)
    c_u = primary_contrasts["EI-Reversal_vs_EI-Uniform"]
    c_d = primary_contrasts["EI-Reversal_vs_EI-DiffMatched"]
    if (
        c_u["delta_pp"] >= 2.0 and c_u["ci_low_pp"] > 0.0 and c_u["holm_p"] < 0.05
        and c_d["delta_pp"] >= 2.0 and c_d["ci_low_pp"] > 0.0 and c_d["holm_p"] < 0.05
    ):
        verdict = "SUPPORTED"
    elif c_u["ci_high_pp"] < 2.0 and c_d["ci_high_pp"] < 2.0:
        verdict = "NOT_SUPPORTED"
    else:
        verdict = "INCONCLUSIVE"

    out = {
        "verdict": verdict,
        "arms": arm_summary,
        "primary_contrasts_first_choice": primary_contrasts,
        "secondary_contrasts_first_choice": secondary_contrasts,
        "e2e_search_contrasts": e2e_contrasts,
    }
    agg_out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 Pillar 2 E2E Search & Analysis")
    ap.add_argument("--mode", choices=["e2e", "analyze"], required=True)
    ap.add_argument("--test-panel", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p2_test_512.jsonl"))
    ap.add_argument("--student-ckpt", type=Path)
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--max-lean-calls", type=int, default=32)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--seed", type=int, default=7331)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--items-out", type=Path)
    ap.add_argument("--eval-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/p2_eval"))
    ap.add_argument("--seeds", default="11,22")
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/runs/p2_eval_agg.json"))
    args = ap.parse_args()

    if args.mode == "analyze":
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
        analyze_pillar2(args.eval_dir, seeds, args.agg_out)
        return

    verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    all_roots = [json.loads(l) for l in args.test_panel.open("r", encoding="utf-8") if l.strip()]
    roots = [r for idx, r in enumerate(all_roots) if idx % sh_n == sh_i]
    pol = FrozenTacGenPolicy(args.student_ckpt, device=args.device)

    args.items_out.parent.mkdir(parents=True, exist_ok=True)
    done_ids: set[str] = set()
    if args.resume and args.items_out.is_file():
        for line in args.items_out.open("r", encoding="utf-8"):
            if line.strip():
                done_ids.add(json.loads(line)["root_id"])

    mode = "a" if (args.resume and args.items_out.is_file()) else "w"
    with args.items_out.open(mode, encoding="utf-8") as fout:
        for r in roots:
            if r["root_id"] in done_ids:
                continue
            rec = eval_root_e2e_search(
                r, pol, args.driver_body, args.lean_repo, args.toolchain_bin,
                max_lean_calls=args.max_lean_calls, k=args.k, seed=args.seed,
            )
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()
    os.chmod(args.items_out, 0o600)


if __name__ == "__main__":
    main()
