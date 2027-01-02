#!/usr/bin/env python3
"""Stage 2 Fresh Disjoint Test Panel Extractor (`S2-Test`: 512 Cold-Verified >= 4-Action Families).

Strictly excludes:
  - All protected panels (Robert panel_256/512/fresh_512, dev710, miniF2F, PutnamBench, numina holdout)
  - All 1,568 Stage 0 manifest families
  - ALL Stage 1 families (P2-Collect, P2-Test, P2-ATOM-Replay, P1-Reserved [P1-Train/Dev/Test])

Cold-verifies every candidate under Lean 4.37.0-rc2 / Mathlib 0c200c9b + private driver v2
(`body_sha=e7ca8fc10b8d3295`) + independent full-file `lake env lean` before admitting to `S2-Test`.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import random
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import pyarrow.parquet as pq

from programme_i.census_replay import ExclusionFilter, goal_state_to_theorem, norm_sha256
from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    verify_driver_v2_file,
)
from programme_i.stage1_build_pools import SHARD_LIMITS, _first_goal_text, _join_goals, _strip_head_by
from programme_i.stage1_p1_extract import extract_one_trajectory


def collect_stage1_blocked_families(s1_data_dir: Path) -> Tuple[Set[str], Set[str], Set[str]]:
    """Return (blocked_family_ids, blocked_raw_families, blocked_root_states) across EVERY Stage 1 pool."""
    fids: Set[str] = set()
    raws: Set[str] = set()
    roots: Set[str] = set()
    rel_paths = (
        "p2_test_512.jsonl",
        "p2_collect_3600.jsonl",
        "p2_atom_replay.jsonl",
        "p1_reserved_pool.jsonl",
        "p1/p1_train.jsonl",
        "p1/p1_dev_256.jsonl",
        "p1/p1_test_512.jsonl",
    )
    for fname in rel_paths:
        p = s1_data_dir / fname
        if not p.is_file():
            continue
        for line in p.open("r", encoding="utf-8"):
            if not line.strip():
                continue
            d = json.loads(line)
            fid = str(d.get("family_id") or "")
            if fid:
                fids.add(fid)
                if ":" in fid:
                    raws.add(fid.split(":", 1)[1])
            if d.get("raw_family"):
                raws.add(str(d["raw_family"]))
            rs = str(d.get("root_state") or "").strip()
            if rs:
                roots.add(rs)
    return fids, raws, roots


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract fresh disjoint S2-Test (512 cold-verified >= 4-action families)")
    ap.add_argument("--hf-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/hf_v061"))
    ap.add_argument("--s1-data-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data"))
    ap.add_argument(
        "--exclusions",
        nargs="+",
        type=Path,
        default=[
            Path("/tmp/lvr-spongn/programme_i/private/robert_panel_exclusions_sha256.json"),
            Path("/tmp/lvr-spongn/programme_i/private/dev710_exclusions_sha256.json"),
            Path("/tmp/lvr-spongn/programme_i/stage1/private/stage0_exclusions_sha256.json"),
        ],
    )
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--target-n", type=int, default=512)
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--seed", type=int, default=2027010202)
    ap.add_argument("--out-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage2/data"))
    args = ap.parse_args()

    _, full_sha = verify_driver_v2_file(args.driver_body)
    ef = ExclusionFilter.from_json_files(args.exclusions, exclude_certs=True)
    s1_fids, s1_raws, s1_roots = collect_stage1_blocked_families(args.s1_data_dir)
    print(
        f"Loaded Stage 1 blocked keys: fam_keys={len(s1_fids)} raw_fams={len(s1_raws)} root_states={len(s1_roots)}",
        flush=True,
    )

    want_cols = [
        "file", "decl_name", "decl", "proof_id", "proof_variant_idx", "ordinal",
        "tactic", "atom_class", "atom_v11", "goals_before", "goals_after",
        "family_id", "family", "problem_cluster_id", "norm_statement_sha256",
        "decl_body_sha256", "decl_sig_sha256", "numina_competition_family_holdout",
        "uses_local_helper", "n_local_defs", "start_byte",
    ]

    # Collect >= 4-action candidates strictly disjoint from Stage 0 + Stage 1 + protected splits
    by_cfg: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    seen_fams: Set[str] = set()
    seen_raws: Set[str] = set()
    seen_stmts: Set[str] = set()
    seen_roots: Set[str] = set()

    for cfg in sorted(SHARD_LIMITS.keys()):
        pq_files = sorted((args.hf_dir / "data" / cfg / "freeze-01").glob("*.parquet"))
        for pq_path in pq_files:
            pf = pq.ParquetFile(pq_path)
            cols = [c for c in want_cols if c in set(pf.schema_arrow.names)]
            rows = pq.read_table(pq_path, columns=cols).to_pylist()
            proofs: Dict[Tuple[str, str, Any], List[Dict[str, Any]]] = defaultdict(list)
            for r in rows:
                if "atom_v11" in r and r["atom_v11"] is False:
                    continue
                fl = str(r.get("file") or "")
                pid = str(r.get("proof_id") or r.get("decl_name") or r.get("decl") or "none")
                proofs[(fl, pid, r.get("proof_variant_idx"))].append(r)

            for (fl, pid, _), prs in proofs.items():
                if len(prs) < 4 or len(prs) > 24:
                    continue
                first = prs[0]
                if any(x.get("uses_local_helper") for x in prs) or any((x.get("n_local_defs") or 0) > 0 for x in prs):
                    continue
                fam_raw = str(first.get("family_id") or first.get("problem_cluster_id") or first.get("family") or fl or pid)
                fam_key = f"{cfg}:{fam_raw}"
                if fam_key in s1_fids or fam_raw in s1_raws or fam_key in seen_fams or fam_raw in seen_raws:
                    continue
                decl_name = str(first.get("decl_name") or first.get("decl") or "")
                decl_sha = first.get("decl_body_sha256") or first.get("decl_sig_sha256")
                ok, _ = ef.is_eligible(
                    config=cfg,
                    family_id=fam_raw,
                    numina_holdout=bool(first.get("numina_competition_family_holdout") or False),
                    decl_sha256=decl_sha,
                    rel_path=fl,
                    decl_name=decl_name,
                )
                if not ok:
                    continue
                stmt_h = str(first.get("norm_statement_sha256") or "")
                if stmt_h and stmt_h in seen_stmts:
                    continue
                prs.sort(key=lambda x: (int(x.get("ordinal") or 0), int(x.get("start_byte") or 0)))
                gb0 = _first_goal_text(prs[0].get("goals_before"))
                if not gb0 or "⊢" not in gb0 or ":=" in gb0.split("⊢", 1)[0] or len(gb0) > 1400:
                    continue
                if gb0.strip() in s1_roots or gb0.strip() in seen_roots:
                    continue
                steps = []
                for x in prs:
                    tac = _strip_head_by(str(x.get("tactic") or ""), x.get("atom_class"))
                    if not tac or len(tac) > 192:
                        steps = []
                        break
                    steps.append(
                        {
                            "tactic": tac,
                            "state_before": _join_goals(x.get("goals_before")),
                            "state_after": _join_goals(x.get("goals_after")),
                        }
                    )
                if len(steps) < 4:
                    continue
                thm = goal_state_to_theorem(gb0, name="pi_s2_target")
                if not thm:
                    continue
                seen_fams.add(fam_key)
                seen_raws.add(fam_raw)
                seen_roots.add(gb0.strip())
                if stmt_h:
                    seen_stmts.add(stmt_h)
                by_cfg[cfg].append(
                    {
                        "root_id": f"s2:{cfg}:{len(seen_fams)}",
                        "config": cfg,
                        "family_id": fam_key,
                        "raw_family": fam_raw,
                        "reference_n_actions": len(steps),
                        "root_state": gb0,
                        "target_text": thm,
                        "other_sorries": 0,
                        "steps": steps,
                    }
                )

    rng = random.Random(args.seed)
    cands: List[Dict[str, Any]] = []
    for cfg in by_cfg:
        rng.shuffle(by_cfg[cfg])
    cfgs = sorted(by_cfg.keys())
    while len(cands) < args.target_n * 6:
        added = False
        for cfg in cfgs:
            if by_cfg[cfg]:
                cands.append(by_cfg[cfg].pop())
                added = True
        if not added:
            break

    print(f"Prepared {len(cands)} fresh disjoint >=4-action candidates across {len(cfgs)} configs", flush=True)

    # Cold-verify through Lean 4.37.0-rc2 + driver v2 until we have exactly target_n = 512 verified >=4 families
    t0 = time.time()
    verified: List[Dict[str, Any]] = []
    attempted = 0
    chunk_sz = args.workers * 4
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        idx = 0
        while idx < len(cands) and len(verified) < args.target_n + 16:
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
                if res is not None and int(res["n_actions"]) >= 4:
                    verified.append(res)
            print(
                f"[S2-Test] attempted={attempted}/{len(cands)} verified={len(verified)}/{args.target_n} ({time.time()-t0:.0f}s)",
                flush=True,
            )

    # Deterministically trim to exact target_n with strict family & root_state dedup + overlap assertions
    seen_out: Set[str] = set()
    seen_out_raws: Set[str] = set()
    seen_out_roots: Set[str] = set()
    final_rows: List[Dict[str, Any]] = []
    for r in verified:
        fid = r["family_id"]
        rfam = fid.split(":", 1)[-1]
        rs = r["root_state"].strip()
        if fid in seen_out or rfam in seen_out_raws or rs in seen_out_roots or rs in s1_roots:
            continue
        seen_out.add(fid)
        seen_out_raws.add(rfam)
        seen_out_roots.add(rs)
        final_rows.append(r)
        if len(final_rows) == args.target_n:
            break

    assert len(final_rows) == args.target_n, f"Only got {len(final_rows)} < {args.target_n}"
    assert len(seen_out & s1_fids) == 0, "Stage 1 family_id overlap detected!"
    assert len(seen_out_raws & s1_raws) == 0, "Stage 1 raw_family overlap detected!"
    assert len(seen_out_roots & s1_roots) == 0, "Stage 1 root_state overlap detected!"

    args.out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(args.out_dir, 0o700)
    out_path = args.out_dir / "s2_test_512.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for r in final_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.chmod(out_path, 0o600)

    agg = {
        "body_sha": full_sha[:16],
        "n_verified": len(final_rows),
        "attempted": attempted,
        "cold_yield_ge4": round(len(verified) / max(1, attempted), 4),
        "wall_s": round(time.time() - t0, 2),
        "total_steps": sum(int(r["n_actions"]) for r in final_rows),
        "mean_actions": round(sum(int(r["n_actions"]) for r in final_rows) / len(final_rows), 2),
        "by_config": dict(sorted(Counter(r["config"] for r in final_rows).items())),
        "overlap_with_stage1_all": len(seen_out & s1_fids),
    }
    (args.out_dir / "s2_test_agg.json").write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
