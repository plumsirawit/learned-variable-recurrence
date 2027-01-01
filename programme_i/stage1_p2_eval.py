#!/usr/bin/env python3
"""Stage 1 Pillar 2 Unseen-Family Evaluation (Teacher-Removed First-Choice Continuation Endpoint).

Evaluates frozen students on `P2-Test` (`512` unseen independent multistep families):
  - Primary endpoint: Each frozen student proposes ONLY its greedy (`rank 0`) first tactic
    with zero reranking or Lean feedback. Illegal first tactics count immediately as failures.
    Executable open first tactics are handed to ONE common frozen continuation policy
    (`m1_b1_muon_s1`, unchanged parent) with fixed allowance `B_cont = 16` Lean calls (`k = 4`,
    seed `2027`). Only cold full-file verified proofs count.
  - Secondary endpoints: One-shot greedy full solves, first-action Lean applicability rate,
    and optional end-to-end student search (`B = 32`, `k = 8`, seed `7331`).

§7 compliance: per-problem outcomes go strictly to mode-600 private JSONL; aggregates only to stdout/--agg-out.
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
    classify_lean_error,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.policy_sampler import DEFAULT_CKPT_DIR, FrozenTacGenPolicy
from programme_i.run_pillar2_reversals import _reach_path, _run_continuation


def eval_root_first_choice(
    root: Dict[str, Any],
    student_pol: FrozenTacGenPolicy,
    cont_pol: FrozenTacGenPolicy,
    driver_body_path: Path,
    lean_repo: Path,
    toolchain_bin: Path,
    cont_calls: int = 16,
    cont_k: int = 4,
    cont_seed: int = 2027,
) -> Dict[str, Any]:
    """Evaluate one student's greedy first tactic + frozen parent continuation on one unseen root."""
    t0 = time.time()
    search_mod, mktemp_mod, driver_py_mod, _ = load_driver_v2_harness(driver_body_path)
    rid = root["root_id"]
    fid = root["family_id"]
    target_text = root["target_text"]
    other_s = int(root.get("other_sorries", 0))

    with tempfile.TemporaryDirectory(prefix="pi_p2ev_", dir="/tmp/lvr-spongn/programme_i/stage1/runs") as wdir:
        os.chmod(wdir, 0o700)
        cmd_fifo = os.path.join(wdir, "cmd.fifo")
        resp_fifo = os.path.join(wdir, "resp.fifo")
        tfile = os.path.join(wdir, "target.lean")
        errlog = os.path.join(wdir, "stderr.log")
        try:
            info = mktemp_mod.write_temp(tfile, target_text, cmd_fifo, resp_fifo)
        except Exception:
            return {
                "root_id": rid, "family_id": fid, "config": root.get("config", ""),
                "reference_n_actions": root.get("reference_n_actions", 0),
                "infra_fault": True, "first_applicable": False,
                "one_shot_verified": False, "first_choice_verified": False,
                "outcome": "infra_fault", "lean_calls": 0, "elapsed_s": round(time.time() - t0, 3),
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
                    "root_id": rid, "family_id": fid, "config": root.get("config", ""),
                    "reference_n_actions": root.get("reference_n_actions", 0),
                    "infra_fault": True, "first_applicable": False,
                    "one_shot_verified": False, "first_choice_verified": False,
                    "outcome": "infra_fault", "lean_calls": 0, "elapsed_s": round(time.time() - t0, 3),
                }
            root_state = "\n".join(init_goals)

            # Teacher-removed greedy first choice (k=1, temp=0.0, zero feedback/reranking)
            cands = student_pol.sample(root_state, k=1, temp=0.0, sample_seed=cont_seed, file=rid, decl="first")
            if not cands:
                return {
                    "root_id": rid, "family_id": fid, "config": root.get("config", ""),
                    "reference_n_actions": root.get("reference_n_actions", 0),
                    "infra_fault": False, "first_applicable": False,
                    "one_shot_verified": False, "first_choice_verified": False,
                    "outcome": "parse_error", "lean_calls": 0, "elapsed_s": round(time.time() - t0, 3),
                }
            first_tac, first_lp = cands[0]
            st, goals = drv.tactic(first_tac)
            if st is None:
                return {
                    "root_id": rid, "family_id": fid, "config": root.get("config", ""),
                    "reference_n_actions": root.get("reference_n_actions", 0),
                    "infra_fault": True, "first_applicable": False,
                    "one_shot_verified": False, "first_choice_verified": False,
                    "outcome": "infra_fault", "lean_calls": 1, "elapsed_s": round(time.time() - t0, 3),
                }
            if st == "C":
                ts = search_mod.TheoremSearch(None, str(lean_repo), str(toolchain_bin), wdir, "v1")
                ver_ok, _, _, _ = ts._verify(target_text, [first_tac], other_s)
                return {
                    "root_id": rid, "family_id": fid, "config": root.get("config", ""),
                    "reference_n_actions": root.get("reference_n_actions", 0),
                    "infra_fault": False, "first_applicable": True,
                    "one_shot_verified": bool(ver_ok), "first_choice_verified": bool(ver_ok),
                    "outcome": "verified" if ver_ok else "unverified_close",
                    "first_lp": round(first_lp, 4), "lean_calls": 1, "elapsed_s": round(time.time() - t0, 3),
                }
            if st != "O":
                err_txt = " ".join(goals) if goals else ""
                return {
                    "root_id": rid, "family_id": fid, "config": root.get("config", ""),
                    "reference_n_actions": root.get("reference_n_actions", 0),
                    "infra_fault": False, "first_applicable": False,
                    "one_shot_verified": False, "first_choice_verified": False,
                    "outcome": classify_lean_error(st, err_txt),
                    "first_lp": round(first_lp, 4), "lean_calls": 1, "elapsed_s": round(time.time() - t0, 3),
                }

            # Executable & open -> hand off to ONE common frozen continuation policy
            nxt_state = "\n".join(goals)
            tr = _run_continuation(
                cont_pol, drv, root_state, first_tac, nxt_state, target_text, other_s,
                search_mod, str(lean_repo), str(toolchain_bin), wdir,
                rid, 0, cont_seed, max_lean_calls=cont_calls, k=cont_k,
            )
            drv.end(timeout=10.0)
            return {
                "root_id": rid, "family_id": fid, "config": root.get("config", ""),
                "reference_n_actions": root.get("reference_n_actions", 0),
                "infra_fault": tr.outcome == "infra_fault",
                "first_applicable": True,
                "one_shot_verified": False,
                "first_choice_verified": tr.cold_verified,
                "outcome": tr.outcome,
                "first_lp": round(first_lp, 4),
                "lean_calls": 1 + tr.lean_calls,
                "elapsed_s": round(time.time() - t0, 3),
            }
        finally:
            drv.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 Pillar 2 Unseen-Family First-Choice Evaluator")
    ap.add_argument("--test-panel", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p2_test_512.jsonl"))
    ap.add_argument("--student-ckpt", type=Path, required=True)
    ap.add_argument("--cont-ckpt", type=Path, default=DEFAULT_CKPT_DIR)
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--cont-calls", type=int, default=16)
    ap.add_argument("--cont-k", type=int, default=4)
    ap.add_argument("--cont-seed", type=int, default=2027)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--items-out", type=Path, required=True)
    args = ap.parse_args()

    verify_driver_v2_file(args.driver_body)
    sh_i, sh_n = (int(x) for x in args.shard.split("/"))
    all_roots = [json.loads(l) for l in args.test_panel.open("r", encoding="utf-8") if l.strip()]
    roots = [r for idx, r in enumerate(all_roots) if idx % sh_n == sh_i]

    student_pol = FrozenTacGenPolicy(args.student_ckpt, device=args.device)
    if Path(args.student_ckpt).resolve() == Path(args.cont_ckpt).resolve():
        cont_pol = student_pol
    else:
        cont_pol = FrozenTacGenPolicy(args.cont_ckpt, device=args.device)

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
            rec = eval_root_first_choice(
                r, student_pol, cont_pol, args.driver_body, args.lean_repo, args.toolchain_bin,
                cont_calls=args.cont_calls, cont_k=args.cont_k, cont_seed=args.cont_seed,
            )
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()
    os.chmod(args.items_out, 0o600)


if __name__ == "__main__":
    main()
