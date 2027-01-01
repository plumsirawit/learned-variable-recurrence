#!/usr/bin/env python3
"""Stage 1 Pillar 1 Cold-Replayed Multistep Trajectory Extractor.

Replays proofs from `p1_reserved_pool.jsonl` (strictly disjoint from all Pillar 2 pools, Stage 0,
and protected splits) through Lean 4.37.0-rc2 / Mathlib 0c200c9b + private driver v2
(`body_sha=e7ca8fc10b8d3295`) + independent full-file cold verification.

Records exact verified transitions `(s_t, a_t, f_t, s_{t+1})` strictly from live Lean REPL replies
(never unverified raw ATOM rows), then partitions strictly at the independent family level into:
  - P1-Test  (512 families: 384 in >=4 actions [primary multistep stratum] + 128 in 2-3 actions)
  - P1-Dev   (256 families in >=4 actions)
  - P1-Train (all remaining cold-verified independent families, target >= 4,000)

§7 compliance: per-trajectory JSONLs stay mode 600 in private scratch; stdout/--agg-out are aggregates only.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import random
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from programme_i.census_replay import detect_focus_change
from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    load_driver_v2_harness,
    verify_driver_v2_file,
)


def extract_one_trajectory(
    item: Dict[str, Any],
    driver_body_path: str,
    lean_repo: str,
    toolchain_bin: str,
    tac_timeout: float = 10.0,
    startup_timeout: float = 120.0,
) -> Optional[Dict[str, Any]]:
    """Cold-replay one proof and return exact REPL-verified transition sequence, else None."""
    search_mod, mktemp_mod, driver_py_mod, full_sha = load_driver_v2_harness(Path(driver_body_path))
    target_text = item["target_text"]
    tactics = [str(s["tactic"]).strip() for s in item["steps"] if str(s.get("tactic", "")).strip()]
    if not target_text.strip() or len(tactics) < 2:
        return None

    with tempfile.TemporaryDirectory(prefix="pi_p1ext_", dir="/tmp/lvr-spongn/programme_i/stage1/runs") as wdir:
        os.chmod(wdir, 0o700)
        cmd_fifo = os.path.join(wdir, "cmd.fifo")
        resp_fifo = os.path.join(wdir, "resp.fifo")
        tfile = os.path.join(wdir, "target.lean")
        errlog = os.path.join(wdir, "stderr.log")
        try:
            info = mktemp_mod.write_temp(tfile, target_text, cmd_fifo, resp_fifo)
        except Exception:
            return None
        drv = driver_py_mod.Driver(
            lean_repo, toolchain_bin, tfile, cmd_fifo, resp_fifo, tac_timeout=tac_timeout, stderr_path=errlog
        )
        transitions: List[Dict[str, Any]] = []
        closed = False
        try:
            drv.start()
            init_goals = drv.initial(timeout=startup_timeout)
            if init_goals is None:
                return None
            cur_goals = list(init_goals)
            cur_state = "\n".join(cur_goals)
            root_state = cur_state
            for tac in tactics:
                st, goals = drv.tactic(tac)
                n_before = len(cur_goals)
                if st == "C":
                    transitions.append(
                        {
                            "s_t": cur_state,
                            "a_t": tac,
                            "s_next": "",
                            "n_goals_before": n_before,
                            "n_goals_after": 0,
                            "focus_changed": n_before > 1,
                            "closed": True,
                        }
                    )
                    closed = True
                    break
                elif st == "O":
                    nxt_goals = list(goals)
                    nxt_state = "\n".join(nxt_goals)
                    transitions.append(
                        {
                            "s_t": cur_state,
                            "a_t": tac,
                            "s_next": nxt_state,
                            "n_goals_before": n_before,
                            "n_goals_after": len(nxt_goals),
                            "focus_changed": detect_focus_change(cur_state, nxt_state),
                            "closed": False,
                        }
                    )
                    cur_goals = nxt_goals
                    cur_state = nxt_state
                else:
                    return None
            drv.end(timeout=10.0)
        finally:
            drv.close()

        if not closed or len(transitions) < 2:
            return None

        accepted_tacs = [tr["a_t"] for tr in transitions]
        ts = search_mod.TheoremSearch(None, lean_repo, toolchain_bin, wdir, "ver")
        other_s = int(info.get("other_sorries_kept", item.get("other_sorries", 0)))
        ver_ok, _, _, _ = ts._verify(target_text, accepted_tacs, other_s)
        if not ver_ok:
            return None

        return {
            "root_id": item["root_id"],
            "config": item["config"],
            "family_id": item["family_id"],
            "target_text": target_text,
            "other_sorries": other_s,
            "root_state": root_state,
            "n_actions": len(transitions),
            "driver_sha_prefix": full_sha[:16],
            "transitions": transitions,
        }


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 1 Pillar 1 Cold-Replayed Multistep Trajectory Extractor")
    ap.add_argument("--pool", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1_reserved_pool.jsonl"))
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--target-ge4", type=int, default=3200, help="Target cold-verified >=4-action families")
    ap.add_argument("--target-23", type=int, default=1700, help="Target cold-verified 2-3-action families")
    ap.add_argument("--out-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data/p1"))
    ap.add_argument("--seed", type=int, default=20270104)
    args = ap.parse_args()

    _, full_sha = verify_driver_v2_file(args.driver_body)
    items = [json.loads(l) for l in args.pool.open("r", encoding="utf-8") if l.strip()]
    long_cands = [x for x in items if int(x["reference_n_actions"]) >= 4]
    short_cands = [x for x in items if int(x["reference_n_actions"]) <= 3]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(args.out_dir, 0o700)

    t0 = time.time()
    verified_ge4: List[Dict[str, Any]] = []
    verified_23: List[Dict[str, Any]] = []
    attempted_ge4 = attempted_23 = 0

    def _collect_bucket(cands: List[Dict[str, Any]], target_n: int, min_len: int, max_len: int) -> tuple[List[Dict[str, Any]], int]:
        collected: List[Dict[str, Any]] = []
        attempted = 0
        chunk_sz = args.workers * 4
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
            idx = 0
            while idx < len(cands) and len(collected) < target_n:
                batch = cands[idx : idx + chunk_sz]
                idx += len(batch)
                futs = [
                    ex.submit(
                        extract_one_trajectory,
                        it,
                        str(args.driver_body),
                        str(args.lean_repo),
                        str(args.toolchain_bin),
                    )
                    for it in batch
                ]
                for fut in concurrent.futures.as_completed(futs):
                    attempted += 1
                    res = fut.result()
                    if res is not None and min_len <= res["n_actions"] <= max_len:
                        collected.append(res)
                print(
                    f"[P1-EXT min={min_len}] attempted={attempted}/{len(cands)} verified={len(collected)}/{target_n} ({time.time()-t0:.0f}s)",
                    flush=True,
                )
        return collected, attempted

    verified_ge4, attempted_ge4 = _collect_bucket(long_cands, args.target_ge4, 4, 32)
    verified_23, attempted_23 = _collect_bucket(short_cands, args.target_23, 2, 3)

    # Deduplicate strictly by family_id
    rng = random.Random(args.seed)
    seen_f: set[str] = set()
    clean_ge4 = []
    for r in verified_ge4:
        if r["family_id"] not in seen_f:
            seen_f.add(r["family_id"])
            clean_ge4.append(r)
    clean_23 = []
    for r in verified_23:
        if r["family_id"] not in seen_f:
            seen_f.add(r["family_id"])
            clean_23.append(r)

    rng.shuffle(clean_ge4)
    rng.shuffle(clean_23)

    # Strictly disjoint splits per stage1_preregistration.md §3.1:
    # P1-Test: 384 (>=4) + 128 (2-3) = 512
    # P1-Dev:  256 (>=4)
    # P1-Train: all remaining (>=4 and 2-3)
    p1_test = clean_ge4[:384] + clean_23[:128]
    p1_dev = clean_ge4[384 : 384 + 256]
    p1_train = clean_ge4[384 + 256 :] + clean_23[128:]

    f_test = {r["family_id"] for r in p1_test}
    f_dev = {r["family_id"] for r in p1_dev}
    f_train = {r["family_id"] for r in p1_train}
    assert len(f_test & f_dev) == 0
    assert len(f_test & f_train) == 0
    assert len(f_dev & f_train) == 0

    def _dump(name: str, rows: List[Dict[str, Any]]) -> None:
        p = args.out_dir / name
        with p.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.chmod(p, 0o600)

    _dump("p1_test_512.jsonl", p1_test)
    _dump("p1_dev_256.jsonl", p1_dev)
    _dump("p1_train.jsonl", p1_train)

    agg = {
        "body_sha": full_sha[:16],
        "wall_s": round(time.time() - t0, 2),
        "attempted_ge4": attempted_ge4,
        "verified_ge4": len(clean_ge4),
        "yield_ge4": round(len(clean_ge4) / attempted_ge4, 4) if attempted_ge4 else 0.0,
        "attempted_23": attempted_23,
        "verified_23": len(clean_23),
        "yield_23": round(len(clean_23) / attempted_23, 4) if attempted_23 else 0.0,
        "splits": {
            "p1_train": {
                "n": len(p1_train),
                "ge4": sum(1 for r in p1_train if r["n_actions"] >= 4),
                "2-3": sum(1 for r in p1_train if r["n_actions"] <= 3),
                "total_steps": sum(r["n_actions"] for r in p1_train),
                "by_config": dict(sorted(Counter(r["config"] for r in p1_train).items())),
            },
            "p1_dev": {
                "n": len(p1_dev),
                "ge4": sum(1 for r in p1_dev if r["n_actions"] >= 4),
                "total_steps": sum(r["n_actions"] for r in p1_dev),
            },
            "p1_test": {
                "n": len(p1_test),
                "ge4": sum(1 for r in p1_test if r["n_actions"] >= 4),
                "2-3": sum(1 for r in p1_test if r["n_actions"] <= 3),
                "total_steps": sum(r["n_actions"] for r in p1_test),
                "by_config": dict(sorted(Counter(r["config"] for r in p1_test).items())),
            },
        },
        "overlaps": {
            "test_vs_dev": len(f_test & f_dev),
            "test_vs_train": len(f_test & f_train),
            "dev_vs_train": len(f_dev & f_train),
        },
    }
    (args.out_dir / "p1_extract_agg.json").write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
