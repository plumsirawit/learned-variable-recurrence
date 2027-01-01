#!/usr/bin/env python3
"""Phase 0B CLI: Cold Lean 4.37.0-rc2 + Driver v2 Trajectory Replay Census on v0.6.1 manifest.

Reads:
  - Stratified manifest Parquet or JSONL (e.g. v061_stratified_manifest_1500.parquet)
  - Private exclusion hash JSONs (robert_panel_exclusions_sha256.json, dev710_exclusions_sha256.json)
  - Private driver v2 body (verified against sha256 prefix e7ca8fc10b8d3295)

Writes (ALL per-item data strictly mode 600 inside /tmp/lvr-spongn/programme_i/):
  - --items-out: per-theorem cold replay results
  - --bank-dir: disjoint private family banks for Pillar 3 (lemma prefixes) and Pillar 2 (reversal roots)
  - --agg-out: §7-safe aggregate census JSON (safe to cite in reports)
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
from typing import Any, Dict, List, Optional, Sequence, Tuple

from programme_i.census_replay import (
    ExclusionFilter,
    ProofSummary,
    aggregate_census,
    goal_state_to_theorem,
    summarize_proof_steps,
)
from programme_i.driver_v2 import (
    DEFAULT_DRIVER_V2_PATH,
    DEFAULT_LEAN_REPO,
    DEFAULT_TOOLCHAIN_BIN,
    classify_lean_error,
    load_driver_v2_harness,
    verify_driver_v2_file,
)
from programme_i.pillar3_lemma_oracle import (
    extract_lemma_statement,
    lemma_is_used_in_continuation,
)


def _normalize_manifest_row(raw: Dict[str, Any], idx: int) -> Dict[str, Any]:
    """Map flexible Parquet/JSONL manifest columns onto a canonical item dict."""
    config = str(raw.get("config") or raw.get("source") or raw.get("dataset") or "unknown")
    family_id = str(
        raw.get("family_id")
        or raw.get("family")
        or raw.get("theorem_family")
        or raw.get("cluster_id")
        or raw.get("rel_path")
        or f"fam_{idx}"
    )
    rel_path = raw.get("rel_path") or raw.get("rel") or raw.get("file") or ""
    decl_name = raw.get("decl_name") or raw.get("decl") or raw.get("theorem_name") or ""
    item_id = str(raw.get("item_id") or raw.get("id") or f"{config}:{idx}")
    target_text = raw.get("target_text") or raw.get("lean_target") or raw.get("sorried_source") or raw.get("source_text") or ""

    # Steps may arrive as a list of dicts, JSON string, or parallel columns (tactics / states_before / states_after)
    steps_raw = raw.get("steps")
    if isinstance(steps_raw, str):
        steps_raw = json.loads(steps_raw)
    steps: List[Dict[str, Optional[str]]] = []
    if isinstance(steps_raw, list):
        for st in steps_raw:
            if isinstance(st, dict):
                steps.append(
                    {
                        "tactic": st.get("tactic") or st.get("action") or "",
                        "state_before": st.get("state_before") or st.get("goal_before") or st.get("goal"),
                        "state_after": st.get("state_after") or st.get("goal_after"),
                    }
                )
            elif isinstance(st, str):
                steps.append({"tactic": st, "state_before": None, "state_after": None})
    else:
        tacs = raw.get("tactics") or []
        if isinstance(tacs, str):
            tacs = json.loads(tacs)
        sbs = raw.get("states_before") or [None] * len(tacs)
        sas = raw.get("states_after") or [None] * len(tacs)
        for t, sb, sa in zip(tacs, sbs, sas):
            steps.append({"tactic": str(t), "state_before": sb, "state_after": sa})

    return {
        "item_id": item_id,
        "config": config,
        "family_id": family_id,
        "rel_path": str(rel_path),
        "decl_name": str(decl_name),
        "decl_sha256": raw.get("decl_body_sha256") or raw.get("decl_sha256"),
        "file_sha256": raw.get("file_sha256"),
        "numina_holdout": bool(raw.get("numina_competition_family_holdout") or False),
        "target_text": str(target_text),
        "other_sorries": int(raw.get("other_sorries") or 0),
        "steps": steps,
    }


def _strip_head_by(tac: str, atom_class: Optional[str]) -> str:
    t = tac.strip()
    if atom_class == "head":
        if t.endswith(":= by"):
            return t[:-5].strip()
        if t.endswith(" by"):
            return t[:-3].strip()
    return t


def _load_step_level_parquet(path: Path) -> List[Dict[str, Any]]:
    """Group Cobra's step-level v0.6.1 manifest Parquet into 1 canonical proof per independent family."""
    from collections import defaultdict
    import pyarrow.parquet as pq

    tbl = pq.read_table(path)
    rows = tbl.to_pylist()
    by_fam: Dict[Tuple[str, str], Dict[Tuple[str, str, Any], List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        cfg = str(r.get("programme_i_config") or r.get("source") or "unknown")
        fam = str(r.get("programme_i_family") or r.get("family_id") or r.get("problem_cluster_id") or r.get("file") or "unknown")
        fl = str(r.get("file") or r.get("replay_source_path") or "")
        pid = str(r.get("proof_id") or r.get("decl_name") or r.get("replay_decl_name") or "none")
        vidx = r.get("proof_variant_idx")
        by_fam[(cfg, fam)][(fl, pid, vidx)].append(r)

    items: List[Dict[str, Any]] = []
    for idx, ((cfg, fam), pmap) in enumerate(sorted(by_fam.items())):
        cands = []
        for pk, prs in pmap.items():
            prs_s = sorted(prs, key=lambda x: (int(x.get("ordinal") or 0), int(x.get("start_byte") or 0)))
            n = len(prs_s)
            sl = str(prs_s[0].get("programme_i_stratum_length") or "")
            loc = 1 if (any(x.get("uses_local_helper") for x in prs_s) or any((x.get("n_local_defs") or 0) > 0 for x in prs_s)) else 0
            b = "1" if n == 1 else ("2-3" if n <= 3 else "4+")
            mismatch = 0 if (not sl or b == sl) else 1
            vidx_i = int(prs_s[0]["proof_variant_idx"]) if prs_s[0].get("proof_variant_idx") is not None else 0
            cands.append((loc, mismatch, vidx_i, str(pk), prs_s))
        cands.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
        _, _, _, _, chosen = cands[0]

        first = chosen[0]
        gb0_list = first.get("goals_before") or []
        gb0 = str(gb0_list[0]) if gb0_list and gb0_list[0] else ""
        target_text = goal_state_to_theorem(gb0, name=f"pi_m_{idx}") if gb0 else ""
        steps: List[Dict[str, Optional[str]]] = []
        for x in chosen:
            gb = x.get("goals_before")
            ga = x.get("goals_after")
            sb = "\n".join(gb) if isinstance(gb, list) and gb else (gb if isinstance(gb, str) else None)
            sa = "\n".join(ga) if isinstance(ga, list) and ga else (ga if isinstance(ga, str) else None)
            tac = _strip_head_by(str(x.get("tactic") or ""), x.get("atom_class"))
            steps.append({"tactic": tac, "state_before": sb, "state_after": sa, "atom_class": x.get("atom_class")})

        items.append(
            {
                "item_id": f"{cfg}:{idx}",
                "config": cfg,
                "family_id": fam,
                "rel_path": str(first.get("replay_source_path") or first.get("file") or ""),
                "decl_name": str(first.get("replay_decl_name") or first.get("decl_name") or first.get("decl") or ""),
                "decl_sha256": first.get("decl_body_sha256") or first.get("decl_sig_sha256"),
                "file_sha256": first.get("source_sha256"),
                "numina_holdout": bool(first.get("numina_competition_family_holdout") or False),
                "target_text": target_text,
                "other_sorries": 0,
                "steps": steps,
                "uses_local_helper": bool(any(x.get("uses_local_helper") for x in chosen)),
                "has_head_row": bool(any(x.get("atom_class") == "head" for x in chosen)),
                "stratum_length_meta": str(first.get("programme_i_stratum_length") or ""),
            }
        )
    return items


def load_manifest(path: Path) -> List[Dict[str, Any]]:
    p = Path(path)
    rows: List[Dict[str, Any]] = []
    if p.suffix == ".parquet":
        import pyarrow.parquet as pq

        pf = pq.ParquetFile(p)
        cols = set(pf.schema_arrow.names)
        if "ordinal" in cols and "programme_i_config" in cols:
            return _load_step_level_parquet(p)
        tbl = pq.read_table(p)
        for idx, rec in enumerate(tbl.to_pylist()):
            rows.append(_normalize_manifest_row(rec, idx))
    else:
        with p.open("r", encoding="utf-8") as f:
            for idx, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                rows.append(_normalize_manifest_row(json.loads(line), idx))
    return rows


def replay_one_item(
    item: Dict[str, Any],
    driver_body_path: str,
    lean_repo: str,
    toolchain_bin: str,
    tac_timeout: float = 10.0,
    startup_timeout: float = 150.0,
) -> Dict[str, Any]:
    """Cold-replay one manifest theorem through Lean 4.37 + driver v2 + full-file verification."""
    t0 = time.time()
    search_mod, mktemp_mod, driver_py_mod, full_sha = load_driver_v2_harness(Path(driver_body_path))
    target_text = item["target_text"]
    tactics = [str(s["tactic"]).strip() for s in item["steps"] if str(s.get("tactic", "")).strip()]
    if not target_text.strip() or not tactics:
        return {
            "item_id": item["item_id"],
            "config": item["config"],
            "family_id": item["family_id"],
            "n_actions": len(tactics),
            "replayed_ok": False,
            "closed_in_repl": False,
            "cold_verified": False,
            "outcome_class": "infra_fault",
            "n_steps_accepted": 0,
            "n_lean_calls": 0,
            "elapsed_s": round(time.time() - t0, 3),
            "driver_sha_prefix": full_sha[:16],
            "replayed_states": [],
            "error": "missing_target_text_or_tactics",
        }

    with tempfile.TemporaryDirectory(prefix="pi_replay_", dir="/tmp/lvr-spongn/programme_i/runs") as wdir:
        os.chmod(wdir, 0o700)
        cmd_fifo = os.path.join(wdir, "cmd.fifo")
        resp_fifo = os.path.join(wdir, "resp.fifo")
        tfile = os.path.join(wdir, "target.lean")
        errlog = os.path.join(wdir, "stderr.log")
        try:
            info = mktemp_mod.write_temp(tfile, target_text, cmd_fifo, resp_fifo)
        except Exception as exc:
            return {
                "item_id": item["item_id"],
                "config": item["config"],
                "family_id": item["family_id"],
                "n_actions": len(tactics),
                "replayed_ok": False,
                "closed_in_repl": False,
                "cold_verified": False,
                "outcome_class": "parse_error",
                "n_steps_accepted": 0,
                "n_lean_calls": 0,
                "elapsed_s": round(time.time() - t0, 3),
                "driver_sha_prefix": full_sha[:16],
                "replayed_states": [],
                "error": f"mktemp:{type(exc).__name__}",
            }

        drv = driver_py_mod.Driver(
            lean_repo, toolchain_bin, tfile, cmd_fifo, resp_fifo, tac_timeout=tac_timeout, stderr_path=errlog
        )
        replayed_states: List[str] = []
        n_accepted = 0
        n_calls = 0
        closed = False
        outcome = "budget_exhausted"
        err_msg = ""
        try:
            drv.start()
            init_goals = drv.initial(timeout=startup_timeout)
            if init_goals is None:
                outcome = "infra_fault"
                err_msg = "initial_timeout_or_death"
            else:
                replayed_states.append("\n".join(init_goals))
                for tac in tactics:
                    n_calls += 1
                    st, goals = drv.tactic(tac)
                    if st == "C":
                        n_accepted += 1
                        replayed_states.append("")
                        closed = True
                        break
                    elif st == "O":
                        n_accepted += 1
                        replayed_states.append("\n".join(goals))
                    else:
                        err_txt = " ".join(goals) if goals else ""
                        outcome = classify_lean_error(st, err_txt)
                        err_msg = f"step_{n_accepted}:{st}"
                        break
                drv.end(timeout=10.0)
        finally:
            drv.close()

        cold_verified = False
        if closed:
            ts = search_mod.TheoremSearch(None, lean_repo, toolchain_bin, wdir, "ver")
            other_s = int(info.get("other_sorries_kept", item.get("other_sorries", 0)))
            ver_ok, rc, n_err, n_sorry = ts._verify(target_text, tactics[:n_accepted], other_s)
            cold_verified = bool(ver_ok)
            outcome = "verified" if cold_verified else "unverified_close"
            if not cold_verified:
                err_msg = f"cold_verify_fail:rc={rc},err={n_err},sorry={n_sorry}"

        return {
            "item_id": item["item_id"],
            "config": item["config"],
            "family_id": item["family_id"],
            "n_actions": len(tactics),
            "replayed_ok": closed,
            "closed_in_repl": closed,
            "cold_verified": cold_verified,
            "outcome_class": outcome,
            "n_steps_accepted": n_accepted,
            "n_lean_calls": n_calls,
            "elapsed_s": round(time.time() - t0, 3),
            "driver_sha_prefix": full_sha[:16],
            "replayed_states": replayed_states,
            "tactics_accepted": tactics[:n_accepted],
            "target_text": target_text,
            "other_sorries": int(info.get("other_sorries_kept", 0)),
            "error": err_msg,
        }


def find_lemma_prefix_case(rec: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """If a cold-verified multistep proof contains a `have`/`suffices` step used later, extract the prefix."""
    tacs: List[str] = rec.get("tactics_accepted") or []
    states: List[str] = rec.get("replayed_states") or []
    if not rec.get("cold_verified") or len(tacs) < 2 or len(states) < len(tacs):
        return None
    for idx, tac in enumerate(tacs[:-1]):
        parsed = extract_lemma_statement(tac)
        if parsed is None:
            continue
        kind, binder, prop = parsed
        # Ensure binder is actually used in the continuation
        cont = tacs[idx + 1 :]
        if not lemma_is_used_in_continuation(binder, cont):
            continue
        return {
            "case_id": f"{rec['item_id']}#s{idx}",
            "item_id": rec["item_id"],
            "config": rec["config"],
            "family_id": rec["family_id"],
            "target_text": rec["target_text"],
            "other_sorries": rec.get("other_sorries", 0),
            "prefix_tactics": tacs[:idx],
            "prefix_state": states[idx],
            "lemma_kind": kind,
            "lemma_binder": binder,
            "lemma_prop": prop,
            "lemma_tactic": tac,
            "remaining_reference_tactics": tacs[idx:],
            "full_reference_tactics": tacs,
        }
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage 0 Phase 0B: Cold Lean 4.37 + driver v2 replay census")
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--exclusions", nargs="*", type=Path, default=[])
    ap.add_argument("--driver-body", type=Path, default=DEFAULT_DRIVER_V2_PATH)
    ap.add_argument("--lean-repo", type=Path, default=DEFAULT_LEAN_REPO)
    ap.add_argument("--toolchain-bin", type=Path, default=DEFAULT_TOOLCHAIN_BIN)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--tac-timeout", type=float, default=10.0)
    ap.add_argument("--limit", type=int, default=0, help="Optional limit for smoke testing (0 = all)")
    ap.add_argument("--exclude-certs", action="store_true", default=True)
    ap.add_argument("--items-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/runs/census_replay_items.jsonl"))
    ap.add_argument("--bank-dir", type=Path, default=Path("/tmp/lvr-spongn/programme_i/data"))
    ap.add_argument("--agg-out", type=Path, default=Path("/tmp/lvr-spongn/programme_i/runs/census_replay_agg.json"))
    args = ap.parse_args()

    _, full_sha = verify_driver_v2_file(args.driver_body)
    ef = ExclusionFilter.from_json_files(args.exclusions, exclude_certs=args.exclude_certs)
    raw_rows = load_manifest(args.manifest)

    eligible: List[Dict[str, Any]] = []
    excl_reasons: Counter = Counter()
    for r in raw_rows:
        ok, reason = ef.is_eligible(
            config=r["config"],
            family_id=r["family_id"],
            numina_holdout=r["numina_holdout"],
            decl_sha256=r["decl_sha256"],
            file_sha256=r["file_sha256"],
            rel_path=r["rel_path"],
            decl_name=r["decl_name"],
        )
        if ok:
            eligible.append(r)
        else:
            excl_reasons[reason] += 1

    if args.limit > 0:
        eligible = eligible[: args.limit]

    args.items_out.parent.mkdir(parents=True, exist_ok=True)
    args.bank_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    results: List[Dict[str, Any]] = []
    summaries: List[ProofSummary] = []
    outcome_counts: Counter = Counter()
    total_lean_calls = 0
    total_replay_s = 0.0

    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {
            ex.submit(
                replay_one_item,
                item,
                str(args.driver_body),
                str(args.lean_repo),
                str(args.toolchain_bin),
                args.tac_timeout,
            ): item
            for item in eligible
        }
        for fut in concurrent.futures.as_completed(futs):
            item = futs[fut]
            rec = fut.result()
            results.append(rec)
            outcome_counts[rec["outcome_class"]] += 1
            total_lean_calls += int(rec["n_lean_calls"])
            total_replay_s += float(rec["elapsed_s"])
            summaries.append(
                summarize_proof_steps(
                    config=item["config"],
                    family_id=item["family_id"],
                    steps=item["steps"],
                    cold_replayed=True,
                    cold_verified=bool(rec["cold_verified"]),
                )
            )

    # Write private item-level records (mode 600)
    with args.items_out.open("w", encoding="utf-8") as f:
        for rec in results:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    os.chmod(args.items_out, 0o600)

    # Bank strictly family-disjoint private prefixes for Pillar 3 (lemma oracle) and Pillar 2 (reversals)
    lemma_cases: List[Dict[str, Any]] = []
    lemma_families: set[str] = set()
    for rec in results:
        if rec["family_id"] in lemma_families:
            continue
        lc = find_lemma_prefix_case(rec)
        if lc is not None:
            lemma_cases.append(lc)
            lemma_families.add(rec["family_id"])

    # Pillar 2 roots: verified multistep (>= 2 actions) from families STRICTLY DISJOINT from Pillar 3
    rng = random.Random(20270101)
    p2_candidates = [
        rec
        for rec in results
        if rec["cold_verified"]
        and rec["n_steps_accepted"] >= 2
        and rec["family_id"] not in lemma_families
    ]
    rng.shuffle(p2_candidates)
    p2_roots: List[Dict[str, Any]] = []
    p2_families: set[str] = set()
    for rec in p2_candidates:
        if rec["family_id"] in p2_families:
            continue
        p2_families.add(rec["family_id"])
        p2_roots.append(
            {
                "root_id": rec["item_id"],
                "config": rec["config"],
                "family_id": rec["family_id"],
                "target_text": rec["target_text"],
                "other_sorries": rec.get("other_sorries", 0),
                "root_state": rec["replayed_states"][0] if rec.get("replayed_states") else "",
                "reference_n_actions": rec["n_steps_accepted"],
            }
        )

    p3_path = args.bank_dir / "pillar3_lemma_prefixes.jsonl"
    p2_path = args.bank_dir / "pillar2_reversal_roots.jsonl"
    for path, rows in ((p3_path, lemma_cases), (p2_path, p2_roots)):
        with path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        os.chmod(path, 0o600)

    agg = aggregate_census(summaries)
    agg.update(
        {
            "body_sha": full_sha[:16],
            "manifest_rows_total": len(raw_rows),
            "manifest_rows_eligible": len(eligible),
            "excluded_counts": dict(sorted(excl_reasons.items())),
            "outcome_counts": dict(sorted(outcome_counts.items())),
            "total_lean_calls": total_lean_calls,
            "wall_s": round(time.time() - t0, 3),
            "sum_worker_s": round(total_replay_s, 3),
            "sec_per_lean_call_worker": round(total_replay_s / total_lean_calls, 4) if total_lean_calls > 0 else None,
            "banked_pillar3_lemma_families": len(lemma_families),
            "banked_pillar2_disjoint_multistep_families": len(p2_families),
            "pillar2_pillar3_family_overlap": len(lemma_families & p2_families),
        }
    )
    args.agg_out.write_text(json.dumps(agg, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
