#!/usr/bin/env python3
"""Stage 1 Disjoint Pool Builder from pinned LVR-FormalMath-v0.6.1@2279ca4d92dd.

Downloads a deterministic high-cold-yield subset of permissive non-cert v0.6.1 Parquet shards
into private scratch, applies ALL mandatory exclusion filters (Robert panels, dev710, Stage 0
manifest families, Numina holdout, CC-BY-SA, certs, legacy mathlib), and partitions strictly
at the independent theorem-family level into pairwise-disjoint Stage 1 pools:
  - P2-Collect      (3,600 multistep families: 1,800 in 2-3 + 1,800 in 4+)
  - P2-Test         (512 multistep families: 256 in 2-3 + 256 in 4+)
  - P2-ATOM-Replay  (50,000 ATOM (goal, tactic) rows from families disjoint from P2-Test & P1)
  - P1-Reserved     (15,000 families: >= 10,000 in 4+ and >= 5,000 in 2-3, disjoint from all P2)

§7 compliance: per-item JSONL pools are written strictly mode 600 to private scratch;
stdout and --agg-out contain aggregate counts and zero-overlap assertions only.
"""
from __future__ import annotations

import argparse
import json
import os
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import pyarrow.parquet as pq
from huggingface_hub import HfApi, hf_hub_download

from programme_i.census_replay import ExclusionFilter, goal_state_to_theorem, norm_sha256

V061_REPO = "plumsirawit/LVR-FormalMath-v0.6.1"
V061_REV = "2279ca4d92dd"

# Deterministic shard caps per high-cold-yield permissive config
SHARD_LIMITS: Dict[str, int] = {
    "workbook": 1,
    "numina": 3,
    "lwm_filtered": 2,
    "stp_lean": 2,
    "goedel_v2": 2,
    "nemotron_cc_by": 1,
}


def download_pinned_shards(cache_dir: Path) -> List[Tuple[str, Path]]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(cache_dir, 0o700)
    api = HfApi()
    info = api.dataset_info(V061_REPO, revision=V061_REV)
    by_cfg: Dict[str, List[str]] = defaultdict(list)
    for s in info.siblings:
        fn = s.rfilename
        if fn.endswith(".parquet"):
            parts = fn.split("/")
            cfg = parts[1] if len(parts) > 1 else parts[0]
            if cfg in SHARD_LIMITS:
                by_cfg[cfg].append(fn)
    out: List[Tuple[str, Path]] = []
    for cfg, limit in SHARD_LIMITS.items():
        files = sorted(by_cfg.get(cfg, []))[:limit]
        for fn in files:
            local = hf_hub_download(
                repo_id=V061_REPO,
                repo_type="dataset",
                revision=V061_REV,
                filename=fn,
                local_dir=str(cache_dir),
            )
            out.append((cfg, Path(local)))
    return out


def _strip_head_by(tac: str, atom_class: Optional[str]) -> str:
    t = tac.strip()
    if atom_class == "head":
        if t.endswith(":= by"):
            return t[:-5].strip()
        if t.endswith(" by"):
            return t[:-3].strip()
    return t


def _first_goal_text(val: Any) -> str:
    if isinstance(val, list) and val and val[0]:
        return str(val[0])
    if isinstance(val, str):
        return val
    return ""


def _join_goals(val: Any) -> Optional[str]:
    if isinstance(val, list) and val:
        return "\n".join(str(x) for x in val if x is not None)
    if isinstance(val, str):
        return val
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Build strictly disjoint Stage 1 Pillar 2 & Pillar 1 pools")
    ap.add_argument("--hf-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/hf_v061"))
    ap.add_argument("--out-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/stage1/data"))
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
    ap.add_argument("--p2-collect", type=int, default=3600)
    ap.add_argument("--p2-test", type=int, default=512)
    ap.add_argument("--p2-replay-rows", type=int, default=50000)
    ap.add_argument("--p1-reserved", type=int, default=15000)
    ap.add_argument("--seed", type=int, default=20270102)
    args = ap.parse_args()

    ef = ExclusionFilter.from_json_files(args.exclusions, exclude_certs=True)
    shards = download_pinned_shards(args.hf_dir)
    print(f"Downloaded/verified {len(shards)} shards from {V061_REPO}@{V061_REV}", flush=True)

    # Extract 1 canonical clean multistep proof per independent family (deduping by family_id & norm_statement_sha256)
    want_cols = [
        "file", "decl_name", "decl", "proof_id", "proof_variant_idx", "ordinal",
        "tactic", "atom_class", "atom_v11", "goals_before", "goals_after",
        "family_id", "family", "problem_cluster_id", "norm_statement_sha256",
        "decl_body_sha256", "decl_sig_sha256", "numina_competition_family_holdout",
        "uses_local_helper", "n_local_defs", "start_byte",
    ]

    # Map global family key -> best proof record, plus collect extra ATOM rows for replay
    fam_proofs: Dict[str, Dict[str, Any]] = {}
    seen_stmt_hashes: Set[str] = set()
    replay_candidates: List[Tuple[str, str, str]] = []  # (fam_key, goal, tactic)
    excl_counts: Counter = Counter()
    cfg_raw_proofs: Counter = Counter()

    for cfg, pq_path in shards:
        pf = pq.ParquetFile(pq_path)
        avail = set(pf.schema_arrow.names)
        cols = [c for c in want_cols if c in avail]
        tbl = pq.read_table(pq_path, columns=cols)
        rows = tbl.to_pylist()

        # Group rows into proofs within this shard
        proofs: Dict[Tuple[str, str, Any], List[Dict[str, Any]]] = defaultdict(list)
        for r in rows:
            if "atom_v11" in r and r["atom_v11"] is False:
                continue
            fl = str(r.get("file") or "")
            pid = str(r.get("proof_id") or r.get("decl_name") or r.get("decl") or "none")
            vidx = r.get("proof_variant_idx")
            proofs[(fl, pid, vidx)].append(r)

        for (fl, pid, vidx), prs in proofs.items():
            cfg_raw_proofs[cfg] += 1
            first = prs[0]
            if any(x.get("uses_local_helper") for x in prs) or any((x.get("n_local_defs") or 0) > 0 for x in prs):
                excl_counts["local_helper_or_def"] += 1
                continue
            fam_raw = str(first.get("family_id") or first.get("problem_cluster_id") or first.get("family") or fl or pid)
            fam_key = f"{cfg}:{fam_raw}"
            decl_name = str(first.get("decl_name") or first.get("decl") or "")
            decl_sha = first.get("decl_body_sha256") or first.get("decl_sig_sha256")
            holdout = bool(first.get("numina_competition_family_holdout") or False)
            ok, reason = ef.is_eligible(
                config=cfg,
                family_id=fam_raw,
                numina_holdout=holdout,
                decl_sha256=decl_sha,
                rel_path=fl,
                decl_name=decl_name,
            )
            if not ok:
                excl_counts[reason] += 1
                continue
            if fam_key in fam_proofs:
                continue
            stmt_h = str(first.get("norm_statement_sha256") or "")
            if stmt_h and stmt_h in seen_stmt_hashes:
                excl_counts["dup_norm_statement"] += 1
                continue

            prs.sort(key=lambda x: (int(x.get("ordinal") or 0), int(x.get("start_byte") or 0)))
            n_steps = len(prs)
            if n_steps < 2 or n_steps > 24:
                continue
            gb0 = _first_goal_text(prs[0].get("goals_before"))
            if not gb0 or "⊢" not in gb0 or ":=" in gb0.split("⊢", 1)[0]:
                continue
            if len(gb0) > 1400:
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
            if len(steps) < 2:
                continue
            thm = goal_state_to_theorem(gb0, name="pi_s1_target")
            if not thm:
                continue

            if stmt_h:
                seen_stmt_hashes.add(stmt_h)
            fam_proofs[fam_key] = {
                "root_id": f"{cfg}:{len(fam_proofs)}",
                "config": cfg,
                "family_id": fam_key,
                "raw_family": fam_raw,
                "rel_path": fl,
                "decl_name": decl_name,
                "reference_n_actions": len(steps),
                "root_state": gb0,
                "target_text": thm,
                "other_sorries": 0,
                "steps": steps,
            }
            if len(replay_candidates) < args.p2_replay_rows * 4:
                for st in steps:
                    sb = st["state_before"]
                    if sb and st["tactic"] and len(st["tactic"]) <= 192:
                        replay_candidates.append((fam_key, sb, st["tactic"]))

    print(f"Eligible clean multistep families extracted: {len(fam_proofs)}", flush=True)

    rng = random.Random(args.seed)
    all_items = list(fam_proofs.values())
    short_items = [x for x in all_items if x["reference_n_actions"] <= 3]
    long_items = [x for x in all_items if x["reference_n_actions"] >= 4]

    # Balanced round-robin shuffle across configs within each length bucket
    def _balanced_order(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        by_c: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for it in items:
            by_c[it["config"]].append(it)
        for c in by_c:
            rng.shuffle(by_c[c])
        out_list: List[Dict[str, Any]] = []
        cfgs = sorted(by_c.keys())
        while True:
            added = False
            for c in cfgs:
                if by_c[c]:
                    out_list.append(by_c[c].pop())
                    added = True
            if not added:
                break
        return out_list

    short_ord = _balanced_order(short_items)
    long_ord = _balanced_order(long_items)

    # Strictly disjoint slice allocation:
    # 1. P2-Test: 256 short + 256 long = 512
    n_t_s = args.p2_test // 2
    n_t_l = args.p2_test - n_t_s
    p2_test = short_ord[:n_t_s] + long_ord[:n_t_l]

    # 2. P2-Collect: 1,800 short + 1,800 long = 3,600
    n_c_s = args.p2_collect // 2
    n_c_l = args.p2_collect - n_c_s
    p2_collect = short_ord[n_t_s : n_t_s + n_c_s] + long_ord[n_t_l : n_t_l + n_c_l]

    # 3. P1-Reserved: up to 10,000 long + 5,000 short (all strictly disjoint from P2-Test and P2-Collect)
    n_p1_l = min(len(long_ord) - (n_t_l + n_c_l), (args.p1_reserved * 2) // 3)
    n_p1_s = min(len(short_ord) - (n_t_s + n_c_s), args.p1_reserved - n_p1_l)
    p1_reserved = (
        long_ord[n_t_l + n_c_l : n_t_l + n_c_l + n_p1_l]
        + short_ord[n_t_s + n_c_s : n_t_s + n_c_s + n_p1_s]
    )

    f_test = {x["family_id"] for x in p2_test}
    f_coll = {x["family_id"] for x in p2_collect}
    f_p1 = {x["family_id"] for x in p1_reserved}

    assert len(f_test) == len(p2_test) == args.p2_test
    assert len(f_coll) == len(p2_collect) == args.p2_collect
    assert len(f_test & f_coll) == 0
    assert len(f_test & f_p1) == 0
    assert len(f_coll & f_p1) == 0

    # 4. P2-ATOM-Replay: strictly disjoint from P2-Test and P1-Reserved
    blocked_replay = f_test | f_p1
    rng.shuffle(replay_candidates)
    p2_replay = [
        {"family_id": fk, "goal": g, "tactic": t}
        for fk, g, t in replay_candidates
        if fk not in blocked_replay
    ][: args.p2_replay_rows]
    f_rep = {x["family_id"] for x in p2_replay}
    assert len(f_rep & f_test) == 0
    assert len(f_rep & f_p1) == 0

    args.out_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(args.out_dir, 0o700)

    def _write_jsonl(path: Path, rows: List[Dict[str, Any]]) -> None:
        with path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.chmod(path, 0o600)

    _write_jsonl(args.out_dir / "p2_test_512.jsonl", p2_test)
    _write_jsonl(args.out_dir / "p2_collect_3600.jsonl", p2_collect)
    _write_jsonl(args.out_dir / "p2_atom_replay.jsonl", p2_replay)
    _write_jsonl(args.out_dir / "p1_reserved_pool.jsonl", p1_reserved)

    agg = {
        "corpus_repo": V061_REPO,
        "corpus_rev": V061_REV,
        "shards_used": len(shards),
        "raw_proofs_scanned": dict(sorted(cfg_raw_proofs.items())),
        "excluded_counts": dict(sorted(excl_counts.items())),
        "total_clean_multistep_families": len(fam_proofs),
        "short_2_3_available": len(short_items),
        "long_4p_available": len(long_items),
        "p2_test": {
            "n": len(p2_test),
            "by_config": dict(sorted(Counter(x["config"] for x in p2_test).items())),
            "2-3": sum(1 for x in p2_test if x["reference_n_actions"] <= 3),
            "4+": sum(1 for x in p2_test if x["reference_n_actions"] >= 4),
        },
        "p2_collect": {
            "n": len(p2_collect),
            "by_config": dict(sorted(Counter(x["config"] for x in p2_collect).items())),
            "2-3": sum(1 for x in p2_collect if x["reference_n_actions"] <= 3),
            "4+": sum(1 for x in p2_collect if x["reference_n_actions"] >= 4),
        },
        "p1_reserved": {
            "n": len(p1_reserved),
            "by_config": dict(sorted(Counter(x["config"] for x in p1_reserved).items())),
            "2-3": sum(1 for x in p1_reserved if x["reference_n_actions"] <= 3),
            "4+": sum(1 for x in p1_reserved if x["reference_n_actions"] >= 4),
        },
        "p2_atom_replay_rows": len(p2_replay),
        "p2_atom_replay_families": len(f_rep),
        "pairwise_overlaps": {
            "p2_test_vs_p2_collect": len(f_test & f_coll),
            "p2_test_vs_p1_reserved": len(f_test & f_p1),
            "p2_collect_vs_p1_reserved": len(f_coll & f_p1),
            "p2_test_vs_p2_replay": len(f_test & f_rep),
            "p1_reserved_vs_p2_replay": len(f_p1 & f_rep),
        },
    }
    agg_path = args.out_dir / "stage1_pools_agg.json"
    agg_path.write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
