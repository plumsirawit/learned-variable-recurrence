#!/usr/bin/env python3
"""Phase 0C CLI: Pillar 3 Lemma Oracle Funnel on Checked Training-Side Multistep Prefixes.

Gate 1: Replay checked reference paths (including intermediate `have`/`suffices`) through driver v2.
Gate 2: Paired 4-arm oracle ladder with frozen small policy (default: m1_b1_muon_s1) under equal
        autonomous continuation budget:
          1. ordinary_search
          2. model_self_proposal
          3. oracle_statement      (reference `have`/`suffices` statement injected; proof & continuation open)
          4. oracle_proved_lemma   (reference `have`/`suffices` + checked subproof injected; continuation open)

§7 compliance: per-case outputs go strictly to mode-600 private JSONL; stdout & --agg-out get aggregates only.
"""
from __future__ import annotations

import argparse
import heapq
import itertools
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.pillar3_lemma_oracle import (
    ArmName,
    LemmaOracleCaseResult,
    aggregate_lemma_funnel,
    extract_lemma_statement,
    lemma_is_used_in_continuation,
)
from programme_i.policy_sampler import DEFAULT_CKPT_DIR, FrozenTacGenPolicy


def _reach_path(drv: Any, root_state: str, path: Sequence[Tuple[str, str]], startup_timeout: float = 150.0) -> bool:
    """Reset driver to root (restarting if driver exited after a prior 'C' close) and replay `path`."""
    if not drv.alive():
        drv.restart()
        init_goals = drv.initial(timeout=startup_timeout)
        if init_goals is None or "\n".join(init_goals) != root_state:
            return False
    else:
        st, goals = drv.reset()
        if st is None:
            drv.restart()
            init_goals = drv.initial(timeout=startup_timeout)
            if init_goals is None or "\n".join(init_goals) != root_state:
                return False
        elif st != "O" or "\n".join(goals) != root_state:
            return False
    for tac, expected in path:
        st, goals = drv.tactic(tac)
        if st != "O" or "\n".join(goals) != expected:
            return False
    return True


def _run_best_first_from_prefix(
    pol: FrozenTacGenPolicy,
    drv: Any,
    root_state: str,
    prefix_path: List[Tuple[str, str]],
    target_text: str,
    other_sorries: int,
    search_mod: Any,
    lean_repo: str,
    toolchain_bin: str,
    wdir: str,
    seed: int,
    case_id: str,
    max_lean_calls: int = 32,
    k: int = 8,
    track_lemma_proposals: bool = False,
    tracked_binder: Optional[str] = None,
) -> Dict[str, Any]:
    """Bounded best-first search from `prefix_path` with full lemma-funnel instrumentation."""
    t0 = time.time()
    if not _reach_path(drv, root_state, prefix_path):
        return {
            "cold_verified": False,
            "infra_fault": True,
            "lean_calls": 0,
            "elapsed_s": round(time.time() - t0, 3),
            "funnel": {"parsed": 0, "accepted": 0, "enqueued": 0, "expanded": 0, "proved": 0},
            "used_in_final_term": False,
        }

    start_state = prefix_path[-1][1] if prefix_path else root_state
    start_n_goals = start_state.count("⊢")
    ctr = itertools.count()
    # heap entries: (-score, tie, path_from_root, state_text, is_lemma_node, lemma_binder, lemma_start_goals)
    heap: List[Tuple[float, int, List[Tuple[str, str]], str, bool, Optional[str], int]] = []
    heapq.heappush(heap, (0.0, next(ctr), list(prefix_path), start_state, False, tracked_binder, start_n_goals))
    seen = {start_state}

    lean_calls = 0
    parsed = accepted = enqueued = expanded = proved = 0
    found_tactics: Optional[List[str]] = None
    found_used_binder: Optional[str] = None

    while heap and lean_calls < max_lean_calls:
        neg_sc, _, path, state, is_lem_node, lem_binder, lem_goals = heapq.heappop(heap)
        if is_lem_node:
            expanded += 1
        if not _reach_path(drv, root_state, path):
            return {
                "cold_verified": False,
                "infra_fault": True,
                "lean_calls": lean_calls,
                "elapsed_s": round(time.time() - t0, 3),
                "funnel": {"parsed": parsed, "accepted": accepted, "enqueued": enqueued, "expanded": expanded, "proved": proved},
                "used_in_final_term": False,
            }

        cands = pol.sample(state, k=k, temp=1.0, sample_seed=seed + lean_calls, file=case_id, decl=f"n{len(path)}")
        for tac, lp in cands:
            if lean_calls >= max_lean_calls:
                break
            lem_info = extract_lemma_statement(tac) if track_lemma_proposals else None
            if lem_info is not None:
                parsed += 1
            lean_calls += 1
            st, goals = drv.tactic(tac)
            if st is None:
                return {
                    "cold_verified": False,
                    "infra_fault": True,
                    "lean_calls": lean_calls,
                    "elapsed_s": round(time.time() - t0, 3),
                    "funnel": {"parsed": parsed, "accepted": accepted, "enqueued": enqueued, "expanded": expanded, "proved": proved},
                    "used_in_final_term": False,
                }
            if st == "C":
                if lem_info is not None:
                    accepted += 1
                    proved += 1
                elif is_lem_node:
                    proved += 1
                found_tactics = [t for t, _ in path] + [tac]
                found_used_binder = lem_binder or (lem_info[1] if lem_info else tracked_binder)
                break
            if st == "O":
                nxt_state = "\n".join(goals)
                if lem_info is not None:
                    accepted += 1
                # Detect if a lemma obligation child was closed (goal count dropped back to pre-lemma count)
                child_is_lem = is_lem_node
                child_binder = lem_binder
                child_lem_goals = lem_goals
                if lem_info is not None:
                    child_is_lem = True
                    child_binder = lem_info[1]
                    child_lem_goals = state.count("⊢")
                elif is_lem_node and len(goals) <= lem_goals:
                    proved += 1
                    child_is_lem = False
                if nxt_state not in seen:
                    seen.add(nxt_state)
                    if lem_info is not None:
                        enqueued += 1
                    heapq.heappush(
                        heap,
                        (
                            neg_sc - lp,
                            next(ctr),
                            path + [(tac, nxt_state)],
                            nxt_state,
                            child_is_lem,
                            child_binder,
                            child_lem_goals,
                        ),
                    )
                u_st, _ = drv.undo()
                if u_st != "O":
                    if not _reach_path(drv, root_state, path):
                        return {
                            "cold_verified": False,
                            "infra_fault": True,
                            "lean_calls": lean_calls,
                            "elapsed_s": round(time.time() - t0, 3),
                            "funnel": {"parsed": parsed, "accepted": accepted, "enqueued": enqueued, "expanded": expanded, "proved": proved},
                            "used_in_final_term": False,
                        }
        if found_tactics is not None:
            break

    cold_verified = False
    used_final = False
    if found_tactics is not None:
        ts = search_mod.TheoremSearch(None, lean_repo, toolchain_bin, wdir, "ver")
        ver_ok, _, _, _ = ts._verify(target_text, found_tactics, other_sorries)
        cold_verified = bool(ver_ok)
        if cold_verified and found_used_binder:
            # Check continuation after the prefix/lemma step uses the binder
            tail = found_tactics[len(prefix_path) :]
            used_final = lemma_is_used_in_continuation(found_used_binder, tail)

    return {
        "cold_verified": cold_verified,
        "infra_fault": False,
        "lean_calls": lean_calls,
        "elapsed_s": round(time.time() - t0, 3),
        "funnel": {"parsed": parsed, "accepted": accepted, "enqueued": enqueued, "expanded": expanded, "proved": proved},
        "used_in_final_term": used_final,
    }


def run_case_all_arms(
    case: Dict[str, Any],
    pol: FrozenTacGenPolicy,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    max_lean_calls: int = 32,
    k: int = 8,
    seed: int = 7331,
) -> List[LemmaOracleCaseResult]:
    """Run all 5 paired arms (reference_replay + 4 policy arms) on one training-side lemma prefix."""
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    out: List[LemmaOracleCaseResult] = []
    cid = case["case_id"]
    fid = case["family_id"]
    target_text = case["target_text"]
    other_s = int(case.get("other_sorries", 0))
    prefix_tacs: List[str] = list(case["prefix_tactics"])
    full_tacs: List[str] = list(case["full_reference_tactics"])
    lemma_tac: str = case["lemma_tactic"]
    lemma_binder: str = case["lemma_binder"]
    lemma_kind: str = case["lemma_kind"]
    lemma_prop: str = case["lemma_prop"]
    stub_tac = f"{lemma_kind} {lemma_binder} : {lemma_prop} := by sorry" if False else f"{lemma_kind} {lemma_binder} : {lemma_prop}"

    with tempfile.TemporaryDirectory(prefix="pi_p3_", dir="/tmp/lvr-spongn/programme_i/runs") as wdir:
        os.chmod(wdir, 0o700)
        cmd_fifo = os.path.join(wdir, "cmd.fifo")
        resp_fifo = os.path.join(wdir, "resp.fifo")
        tfile = os.path.join(wdir, "target.lean")
        errlog = os.path.join(wdir, "stderr.log")
        info = mktemp_mod.write_temp(tfile, target_text, cmd_fifo, resp_fifo)
        other_s = int(info.get("other_sorries_kept", other_s))
        drv = driver_py_mod.Driver(
            str(lean_repo), str(toolchain_bin), tfile, cmd_fifo, resp_fifo, tac_timeout=10.0, stderr_path=errlog
        )
        try:
            drv.start()
            init_goals = drv.initial(timeout=150.0)
            if init_goals is None:
                for arm in ("reference_replay", "ordinary_search", "model_self_proposal", "oracle_statement", "oracle_proved_lemma"):
                    out.append(LemmaOracleCaseResult(cid, fid, arm, False, infra_fault=True))  # type: ignore[arg-type]
                return out
            root_state = "\n".join(init_goals)

            # 1. Gate 1: reference_replay through driver v2
            t0 = time.time()
            prefix_path: List[Tuple[str, str]] = []
            proved_lemma_path: List[Tuple[str, str]] = []
            ref_ok = True
            ref_closed = False
            n_pre_goals = root_state.count("⊢")
            lemma_idx = len(prefix_tacs)
            oracle_proved_steps = 0
            lemma_subproof_done = False
            for idx, tac in enumerate(full_tacs):
                st, goals = drv.tactic(tac)
                if st == "C":
                    ref_closed = True
                    break
                if st != "O":
                    ref_ok = False
                    break
                s_txt = "\n".join(goals)
                if idx < lemma_idx:
                    prefix_path.append((tac, s_txt))
                    n_pre_goals = len(goals)
                elif idx == lemma_idx:
                    proved_lemma_path = list(prefix_path) + [(tac, s_txt)]
                    oracle_proved_steps = 1
                    # If the lemma tactic itself proved the lemma inline (e.g. `have h : P := by omega`),
                    # goal count stays at n_pre_goals and the lemma is already proved!
                    if len(goals) <= n_pre_goals:
                        lemma_subproof_done = True
                elif not lemma_subproof_done:
                    proved_lemma_path.append((tac, s_txt))
                    oracle_proved_steps += 1
                    if len(goals) <= n_pre_goals:
                        lemma_subproof_done = True

            ref_cold_ver = False
            if ref_ok and ref_closed:
                ts = search_mod.TheoremSearch(None, str(lean_repo), str(toolchain_bin), wdir, "refver")
                ver_ok, _, _, _ = ts._verify(target_text, full_tacs, other_s)
                ref_cold_ver = bool(ver_ok)

            out.append(
                LemmaOracleCaseResult(
                    case_id=cid,
                    family_id=fid,
                    arm="reference_replay",
                    cold_verified=ref_cold_ver,
                    proposals_parsed=1,
                    proposals_accepted=1 if ref_ok else 0,
                    proposals_enqueued=1 if ref_ok else 0,
                    proposals_expanded=1 if ref_ok else 0,
                    proposals_proved=1 if ref_cold_ver else 0,
                    used_in_final_term=ref_cold_ver,
                    autonomous_lean_calls=len(full_tacs),
                    oracle_supplied_steps=0,
                    elapsed_s=round(time.time() - t0, 3),
                    infra_fault=False,
                )
            )

            # 2. ordinary_search from prefix
            r_ord = _run_best_first_from_prefix(
                pol, drv, root_state, prefix_path, target_text, other_s, search_mod,
                str(lean_repo), str(toolchain_bin), wdir, seed, cid, max_lean_calls, k,
                track_lemma_proposals=False,
            )
            out.append(
                LemmaOracleCaseResult(
                    case_id=cid, family_id=fid, arm="ordinary_search",
                    cold_verified=r_ord["cold_verified"],
                    autonomous_lean_calls=r_ord["lean_calls"],
                    elapsed_s=r_ord["elapsed_s"],
                    infra_fault=r_ord["infra_fault"],
                )
            )

            # 3. model_self_proposal (instrumented search tracking model's own have/suffices proposals)
            r_self = _run_best_first_from_prefix(
                pol, drv, root_state, prefix_path, target_text, other_s, search_mod,
                str(lean_repo), str(toolchain_bin), wdir, seed, cid, max_lean_calls, k,
                track_lemma_proposals=True,
            )
            fn = r_self["funnel"]
            out.append(
                LemmaOracleCaseResult(
                    case_id=cid, family_id=fid, arm="model_self_proposal",
                    cold_verified=r_self["cold_verified"],
                    proposals_parsed=fn["parsed"], proposals_accepted=fn["accepted"],
                    proposals_enqueued=fn["enqueued"], proposals_expanded=fn["expanded"],
                    proposals_proved=fn["proved"],
                    used_in_final_term=r_self["used_in_final_term"],
                    autonomous_lean_calls=r_self["lean_calls"],
                    elapsed_s=r_self["elapsed_s"],
                    infra_fault=r_self["infra_fault"],
                )
            )

            # 4. oracle_statement (inject `have h : P` statement only; proof & continuation open)
            stmt_accepted = False
            stmt_path = list(prefix_path)
            if _reach_path(drv, root_state, prefix_path):
                st, goals = drv.tactic(stub_tac)
                if st == "O":
                    stmt_accepted = True
                    stmt_path.append((stub_tac, "\n".join(goals)))
            if stmt_accepted:
                r_stmt = _run_best_first_from_prefix(
                    pol, drv, root_state, stmt_path, target_text, other_s, search_mod,
                    str(lean_repo), str(toolchain_bin), wdir, seed, cid, max_lean_calls, k,
                    track_lemma_proposals=False, tracked_binder=lemma_binder,
                )
                out.append(
                    LemmaOracleCaseResult(
                        case_id=cid, family_id=fid, arm="oracle_statement",
                        cold_verified=r_stmt["cold_verified"],
                        proposals_parsed=1, proposals_accepted=1, proposals_enqueued=1,
                        proposals_expanded=1, proposals_proved=1 if r_stmt["cold_verified"] else 0,
                        used_in_final_term=r_stmt["used_in_final_term"],
                        autonomous_lean_calls=r_stmt["lean_calls"],
                        oracle_supplied_steps=1,
                        elapsed_s=r_stmt["elapsed_s"],
                        infra_fault=r_stmt["infra_fault"],
                    )
                )
            else:
                out.append(
                    LemmaOracleCaseResult(
                        case_id=cid, family_id=fid, arm="oracle_statement",
                        cold_verified=False, proposals_parsed=1, proposals_accepted=0,
                        oracle_supplied_steps=1,
                    )
                )

            # 5. oracle_proved_lemma (supply checked lemma proof, resume continuation)
            if proved_lemma_path and len(proved_lemma_path) > len(prefix_path):
                r_prv = _run_best_first_from_prefix(
                    pol, drv, root_state, proved_lemma_path, target_text, other_s, search_mod,
                    str(lean_repo), str(toolchain_bin), wdir, seed, cid, max_lean_calls, k,
                    track_lemma_proposals=False, tracked_binder=lemma_binder,
                )
                out.append(
                    LemmaOracleCaseResult(
                        case_id=cid, family_id=fid, arm="oracle_proved_lemma",
                        cold_verified=r_prv["cold_verified"],
                        proposals_parsed=1, proposals_accepted=1, proposals_enqueued=1,
                        proposals_expanded=1, proposals_proved=1,
                        used_in_final_term=r_prv["used_in_final_term"],
                        autonomous_lean_calls=r_prv["lean_calls"],
                        oracle_supplied_steps=oracle_proved_steps,
                        elapsed_s=r_prv["elapsed_s"],
                        infra_fault=r_prv["infra_fault"],
                    )
                )
            else:
                out.append(
                    LemmaOracleCaseResult(
                        case_id=cid, family_id=fid, arm="oracle_proved_lemma",
                        cold_verified=False, proposals_parsed=1, proposals_accepted=0,
                        oracle_supplied_steps=oracle_proved_steps,
                    )
                )
            drv.end(timeout=10.0)
        finally:
            drv.close()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 0 Phase 0C: Pillar 3 Lemma Oracle Funnel")
    ap.add_argument("--prefixes", type=Path, default=Path("/tmp/lvr-spongn/programme_i/data/pillar3_lemma_prefixes.jsonl"))
    ap.add_argument("--ckpt-dir", type=Path, default=DEFAULT_CKPT_DIR)
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--max-cases", type=int, default=64)
    ap.add_argument("--shard", default="0/1", help="Optional i/n shard split across parallel workers")
    ap.add_argument("--max-lean-calls", type=int, default=32)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--seed", type=int, default=7331)
    ap.add_argument("--items-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/runs/pillar3_oracle_items.jsonl"))
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/runs/pillar3_oracle_agg.json"))
    args = ap.parse_args()

    _, full_sha = verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    cases_all = [json.loads(line) for line in args.prefixes.open("r", encoding="utf-8") if line.strip()][: args.max_cases]
    cases = [c for idx, c in enumerate(cases_all) if idx % sh_n == sh_i]
    pol = FrozenTacGenPolicy(args.ckpt_dir, device=args.device)

    all_results: List[LemmaOracleCaseResult] = []
    t0 = time.time()
    for case in cases:
        all_results.extend(
            run_case_all_arms(
                case,
                pol,
                args.driver_body,
                args.lean_repo,
                args.toolchain_bin,
                max_lean_calls=args.max_lean_calls,
                k=args.k,
                seed=args.seed,
            )
        )

    args.items_out.parent.mkdir(parents=True, exist_ok=True)
    with args.items_out.open("w", encoding="utf-8") as f:
        for r in all_results:
            f.write(json.dumps(r.__dict__, ensure_ascii=False) + "\n")
    os.chmod(args.items_out, 0o600)

    agg = aggregate_lemma_funnel(all_results)
    agg["meta"] = {
        "body_sha": full_sha[:16],
        "policy": pol.name,
        "n_params": pol.n_params,
        "n_cases": len(cases),
        "max_lean_calls": args.max_lean_calls,
        "k": args.k,
        "seed": args.seed,
        "total_wall_s": round(time.time() - t0, 3),
    }
    args.agg_out.write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
