#!/usr/bin/env python3
"""Phase 0D CLI: Pillar 2 Counterfactual Continuation-Reversal Feasibility Pilot.

Bounded Stage 0 budget (2027-01-01_chatgpt_extension_note.md §2):
  - 64 eligible training roots (strictly disjoint families)
  - 4 policy-ranked candidates per root (ranking recorded BEFORE search)
  - 2 paired continuation seeds per executable candidate (default: 101, 102)
  - 16 Lean calls per continuation (upper bound: 64 * 4 * 2 * 16 = 8,192 continuation calls)
  - Independent cold full-file verification for every closure.
  - Excludes infra-faulted roots by fixed pre-collection rule; separates parse/exec/exhaustion/infra.

§7 compliance: per-root records stay in mode-600 private JSONL; stdout & --agg-out get aggregates only.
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
    OutcomeClass,
    classify_lean_error,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.pillar2_reversals import (
    CandidateSlateEntry,
    ContinuationTrial,
    RootSlateResult,
    aggregate_reversal_pilot,
)
from programme_i.policy_sampler import DEFAULT_CKPT_DIR, FrozenTacGenPolicy


def _reach_path(drv: Any, root_state: str, path: Sequence[Tuple[str, str]], startup_timeout: float = 150.0) -> bool:
    """Reset driver to root (restarting cleanly if a prior 'C' close ended the REPL) and replay `path`."""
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


def _run_continuation(
    pol: FrozenTacGenPolicy,
    drv: Any,
    root_state: str,
    first_tactic: str,
    first_next_state: str,
    target_text: str,
    other_sorries: int,
    search_mod: Any,
    lean_repo: str,
    toolchain_bin: str,
    wdir: str,
    root_id: str,
    cand_rank: int,
    seed: int,
    max_lean_calls: int = 16,
    k: int = 4,
) -> ContinuationTrial:
    """Run one bounded continuation search (`<= max_lean_calls` Lean calls) after `first_tactic`."""
    t0 = time.time()
    start_path = [(first_tactic, first_next_state)]
    ctr = itertools.count()
    heap: List[Tuple[float, int, List[Tuple[str, str]], str]] = []
    heapq.heappush(heap, (0.0, next(ctr), start_path, first_next_state))
    seen = {first_next_state}

    lean_calls = 0
    found_tactics: Optional[List[str]] = None
    infra_fault = False

    while heap and lean_calls < max_lean_calls:
        neg_sc, _, path, state = heapq.heappop(heap)
        if not _reach_path(drv, root_state, path):
            infra_fault = True
            break
        cands = pol.sample(
            state,
            k=k,
            temp=1.0,
            sample_seed=seed,
            file=f"{root_id}|r{cand_rank}",
            decl=f"c{lean_calls}",
        )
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

    if infra_fault:
        return ContinuationTrial(seed=seed, outcome="infra_fault", lean_calls=lean_calls, elapsed_s=round(time.time() - t0, 3), cold_verified=False)

    if found_tactics is not None:
        ts = search_mod.TheoremSearch(None, lean_repo, toolchain_bin, wdir, f"v_{cand_rank}_{seed}")
        ver_ok, _, _, _ = ts._verify(target_text, found_tactics, other_sorries)
        if ver_ok:
            return ContinuationTrial(seed=seed, outcome="verified", lean_calls=lean_calls, elapsed_s=round(time.time() - t0, 3), cold_verified=True)
        return ContinuationTrial(seed=seed, outcome="unverified_close", lean_calls=lean_calls, elapsed_s=round(time.time() - t0, 3), cold_verified=False)

    return ContinuationTrial(seed=seed, outcome="budget_exhausted", lean_calls=lean_calls, elapsed_s=round(time.time() - t0, 3), cold_verified=False)


def run_one_root(
    root: Dict[str, Any],
    pol: FrozenTacGenPolicy,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    n_candidates: int = 4,
    sample_k_proposal: int = 12,
    seeds: Tuple[int, ...] = (101, 102),
    max_lean_calls: int = 16,
    cont_k: int = 4,
    proposal_seed: int = 7331,
) -> RootSlateResult:
    """Evaluate fixed candidate slate on one eligible training root with paired continuation seeds."""
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    rid = root["root_id"]
    fid = root["family_id"]
    target_text = root["target_text"]
    other_s = int(root.get("other_sorries", 0))

    with tempfile.TemporaryDirectory(prefix="pi_p2_", dir="/tmp/lvr-spongn/programme_i/runs") as wdir:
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
        entries: List[CandidateSlateEntry] = []
        try:
            drv.start()
            init_goals = drv.initial(timeout=150.0)
            if init_goals is None:
                return RootSlateResult(
                    root_id=rid,
                    family_id=fid,
                    candidates=(CandidateSlateEntry(0, 0.0, None, False, "infra_fault", 0.0, ()),),
                    seeds=seeds,
                )
            root_state = "\n".join(init_goals)

            # 1. Record frozen proposal ranking BEFORE any Lean search
            slate = pol.sample(
                root_state,
                k=sample_k_proposal,
                temp=1.0,
                sample_seed=proposal_seed,
                file=rid,
                decl="root_slate",
            )[:n_candidates]

            # 2. Check each candidate in original Lean context + paired continuations
            for rank, (tac, lp) in enumerate(slate):
                t_chk = time.time()
                if not _reach_path(drv, root_state, ()):
                    entries.append(CandidateSlateEntry(rank, lp, None, False, "infra_fault", round(time.time() - t_chk, 3), (), tac))
                    continue
                st, goals = drv.tactic(tac)
                chk_s = round(time.time() - t_chk, 3)
                if st == "C":
                    ts = search_mod.TheoremSearch(None, str(lean_repo), str(toolchain_bin), wdir, f"v1_{rank}")
                    ver_ok, _, _, _ = ts._verify(target_text, [tac], other_s)
                    oc: OutcomeClass = "verified" if ver_ok else "unverified_close"
                    entries.append(CandidateSlateEntry(rank, lp, None, True, oc, chk_s, (), tac))
                elif st == "O":
                    nxt_state = "\n".join(goals)
                    trials: List[ContinuationTrial] = []
                    for s in seeds:
                        tr = _run_continuation(
                            pol, drv, root_state, tac, nxt_state, target_text, other_s,
                            search_mod, str(lean_repo), str(toolchain_bin), wdir,
                            rid, rank, s, max_lean_calls=max_lean_calls, k=cont_k,
                        )
                        trials.append(tr)
                    entries.append(CandidateSlateEntry(rank, lp, None, True, "budget_exhausted", chk_s, tuple(trials), tac))
                else:
                    err_txt = " ".join(goals) if goals else ""
                    oc = classify_lean_error(st, err_txt)
                    entries.append(CandidateSlateEntry(rank, lp, None, False, oc, chk_s, (), tac))
            drv.end(timeout=10.0)
        finally:
            drv.close()

    return RootSlateResult(root_id=rid, family_id=fid, candidates=tuple(entries), seeds=seeds)


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 0 Phase 0D: Pillar 2 Counterfactual Reversal Feasibility Pilot")
    ap.add_argument("--roots", type=Path, default=Path("/tmp/lvr-spongn/programme_i/data/pillar2_reversal_roots.jsonl"))
    ap.add_argument("--ckpt-dir", type=Path, default=DEFAULT_CKPT_DIR)
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--n-roots", type=int, default=64)
    ap.add_argument("--shard", default="0/1", help="Optional i/n shard split across parallel workers")
    ap.add_argument("--n-candidates", type=int, default=4)
    ap.add_argument("--seeds", default="101,102")
    ap.add_argument("--max-lean-calls", type=int, default=16)
    ap.add_argument("--cont-k", type=int, default=4)
    ap.add_argument("--resume", action="store_true", help="Skip root_ids already present in --items-out")
    ap.add_argument("--items-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/runs/pillar2_reversals_items.jsonl"))
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/runs/pillar2_reversals_agg.json"))
    args = ap.parse_args()

    _, full_sha = verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    seeds = tuple(int(x.strip()) for x in args.seeds.split(",") if x.strip())
    roots_all = [json.loads(line) for line in args.roots.open("r", encoding="utf-8") if line.strip()][: args.n_roots]
    roots = [r for idx, r in enumerate(roots_all) if idx % sh_n == sh_i]
    pol = FrozenTacGenPolicy(args.ckpt_dir, device=args.device)

    args.items_out.parent.mkdir(parents=True, exist_ok=True)
    results: List[RootSlateResult] = []
    done_ids: set[str] = set()
    if args.resume and args.items_out.is_file():
        with args.items_out.open("r", encoding="utf-8") as fin:
            for line in fin:
                if not line.strip():
                    continue
                d = json.loads(line)
                done_ids.add(d["root_id"])
                cands = tuple(
                    CandidateSlateEntry(
                        rank=c["rank"],
                        proposal_logprob=c["proposal_logprob"],
                        forecast_prob=c["forecast_prob"],
                        executable=c["executable"],
                        check_outcome=c["check_outcome"],
                        check_elapsed_s=c["check_elapsed_s"],
                        continuations=tuple(ContinuationTrial(**ct) for ct in c["continuations"]),
                        tactic=c.get("tactic", ""),
                    )
                    for c in d["candidates"]
                )
                results.append(RootSlateResult(root_id=d["root_id"], family_id=d["family_id"], candidates=cands, seeds=tuple(d["seeds"])))

    mode = "a" if (args.resume and args.items_out.is_file()) else "w"
    t0 = time.time()
    with args.items_out.open(mode, encoding="utf-8") as fout:
        for r in roots:
            if r["root_id"] in done_ids:
                continue
            res = run_one_root(
                r,
                pol,
                args.driver_body,
                args.lean_repo,
                args.toolchain_bin,
                n_candidates=args.n_candidates,
                seeds=seeds,
                max_lean_calls=args.max_lean_calls,
                cont_k=args.cont_k,
            )
            results.append(res)
            rec = {
                "root_id": res.root_id,
                "family_id": res.family_id,
                "config": r.get("config", ""),
                "reference_n_actions": r.get("reference_n_actions", 0),
                "root_state": r.get("root_state", ""),
                "seeds": list(res.seeds),
                "candidates": [
                    {
                        **{k: v for k, v in c.__dict__.items() if k != "continuations"},
                        "continuations": [ct.__dict__ for ct in c.continuations],
                    }
                    for c in res.candidates
                ],
            }
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()
    os.chmod(args.items_out, 0o600)

    agg = aggregate_reversal_pilot(results)
    agg["meta"] = {
        "body_sha": full_sha[:16],
        "policy": pol.name,
        "n_params": pol.n_params,
        "n_roots_requested": len(roots),
        "n_candidates": args.n_candidates,
        "seeds": list(seeds),
        "max_lean_calls_per_cont": args.max_lean_calls,
        "max_cont_calls_cap": len(roots) * args.n_candidates * len(seeds) * args.max_lean_calls,
        "wall_s": round(time.time() - t0, 3),
    }
    args.agg_out.write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
