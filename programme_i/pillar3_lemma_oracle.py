"""Stage 0 Pillar 3: Lemma Oracle Funnel & Driver-v2 Reference Replay Diagnostics.

Implements the diagnostic ladder from 2027-01-01_chatgpt_extension_note.md §3:
  1. `reference_replay`      — Replay the checked reference path (including intermediate `have`/`suffices`)
                               through driver v2 first. If this fails, fix the interface before running inference.
  2. `ordinary_search`       — Baseline frozen small policy search from the same prefix (no lemma oracle).
  3. `model_self_proposal`   — Model proposes an intermediate lemma statement and proves both obligations.
  4. `oracle_statement`      — Reference intermediate statement supplied; proof & continuation left open.
  5. `oracle_proved_lemma`   — Checked proof of reference intermediate statement supplied; continuation open.

Tracks the exact funnel counters required by §3:
  parsed -> accepted -> enqueued -> expanded -> proved -> used_in_final_term -> cold_verified
and reports oracle-saved calls/time separately (never credited to the autonomous prover).
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Literal, Optional, Sequence, Tuple

ArmName = Literal[
    "reference_replay",
    "ordinary_search",
    "model_self_proposal",
    "oracle_statement",
    "oracle_proved_lemma",
]

ARM_ORDER: Tuple[ArmName, ...] = (
    "reference_replay",
    "ordinary_search",
    "model_self_proposal",
    "oracle_statement",
    "oracle_proved_lemma",
)

# Match `have h : T := ...`, `have h : T := by`, `have h : T`, or `suffices h : T by`
_HAVE_STMT_RE = re.compile(r"^\s*(have|suffices)\s+([A-Za-z_][\w']*)\s*:\s*(.+?)(?:\s*:=.*|\s+by\b.*)?$")


def extract_lemma_statement(tactic: str) -> Optional[Tuple[str, str, str]]:
    """Parse `(kind, binder_name, proposition_type)` from a `have` or `suffices` tactic, else None."""
    s = tactic.strip()
    m = _HAVE_STMT_RE.match(s)
    if not m:
        return None
    kind, name, prop = m.group(1), m.group(2), m.group(3).strip()
    if not prop:
        return None
    return kind, name, prop


def lemma_is_used_in_continuation(binder_name: str, continuation_tactics: Sequence[str]) -> bool:
    """Check whether `binder_name` appears as an identifier in any continuation tactic."""
    pat = re.compile(rf"\b{re.escape(binder_name)}\b")
    return any(bool(pat.search(t)) for t in continuation_tactics)


@dataclass(frozen=True)
class LemmaOracleCaseResult:
    """One paired diagnostic run on a single training-side multistep prefix."""

    case_id: str
    family_id: str
    arm: ArmName
    cold_verified: bool
    proposals_parsed: int = 0
    proposals_accepted: int = 0
    proposals_enqueued: int = 0
    proposals_expanded: int = 0
    proposals_proved: int = 0
    used_in_final_term: bool = False
    autonomous_lean_calls: int = 0
    oracle_supplied_steps: int = 0
    elapsed_s: float = 0.0
    infra_fault: bool = False


def aggregate_lemma_funnel(results: Iterable[LemmaOracleCaseResult]) -> Dict[str, object]:
    """Produce §7-safe aggregate funnel metrics and paired contrasts against `ordinary_search`."""
    by_arm: Dict[str, List[LemmaOracleCaseResult]] = defaultdict(list)
    by_case: Dict[str, Dict[str, LemmaOracleCaseResult]] = defaultdict(dict)

    for r in results:
        by_arm[r.arm].append(r)
        by_case[r.case_id][r.arm] = r

    def _rate(a: int, b: int) -> float:
        return round(a / b, 6) if b > 0 else 0.0

    arm_stats: Dict[str, Dict[str, object]] = {}
    for arm in ARM_ORDER:
        rows = by_arm.get(arm, [])
        clean = [r for r in rows if not r.infra_fault]
        n = len(clean)
        fams = {r.family_id for r in clean}
        ver = sum(1 for r in clean if r.cold_verified)
        parsed = sum(r.proposals_parsed for r in clean)
        acc = sum(r.proposals_accepted for r in clean)
        enq = sum(r.proposals_enqueued for r in clean)
        exp = sum(r.proposals_expanded for r in clean)
        prv = sum(r.proposals_proved for r in clean)
        used = sum(1 for r in clean if r.used_in_final_term and r.cold_verified)
        auto_calls = sum(r.autonomous_lean_calls for r in clean)
        oracle_steps = sum(r.oracle_supplied_steps for r in clean)
        wall_s = sum(r.elapsed_s for r in clean)
        arm_stats[arm] = {
            "cases_total": len(rows),
            "cases_clean": n,
            "infra_faults": len(rows) - n,
            "independent_families": len(fams),
            "cold_verified": ver,
            "cold_verified_rate": _rate(ver, n),
            "funnel": {
                "parsed": parsed,
                "accepted": acc,
                "enqueued": enq,
                "expanded": exp,
                "proved": prv,
                "used_in_verified_final_term": used,
                "expanded_fraction_of_parsed": _rate(exp, parsed),
                "proved_fraction_of_expanded": _rate(prv, exp),
            },
            "autonomous_lean_calls": auto_calls,
            "oracle_supplied_steps": oracle_steps,
            "wall_s": round(wall_s, 3),
        }

    # Paired gained/lost vs ordinary_search
    paired_vs_ordinary: Dict[str, Dict[str, object]] = {}
    for arm in ("model_self_proposal", "oracle_statement", "oracle_proved_lemma"):
        n_pairs = 0
        gained = 0
        lost = 0
        both = 0
        neither = 0
        for cid, arm_map in by_case.items():
            base = arm_map.get("ordinary_search")
            alt = arm_map.get(arm)
            if base is None or alt is None or base.infra_fault or alt.infra_fault:
                continue
            n_pairs += 1
            if alt.cold_verified and not base.cold_verified:
                gained += 1
            elif base.cold_verified and not alt.cold_verified:
                lost += 1
            elif alt.cold_verified and base.cold_verified:
                both += 1
            else:
                neither += 1
        paired_vs_ordinary[arm] = {
            "n_pairs": n_pairs,
            "gained": gained,
            "lost": lost,
            "both_solved": both,
            "neither_solved": neither,
            "delta_pp": round(100.0 * (gained - lost) / n_pairs, 3) if n_pairs > 0 else 0.0,
        }

    return {
        "by_arm": arm_stats,
        "paired_vs_ordinary": paired_vs_ordinary,
    }
