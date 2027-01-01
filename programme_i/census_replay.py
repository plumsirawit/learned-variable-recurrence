"""Stage 0 Trajectory & Independent-Family Census + Cold-Replay Audit for v0.6.1.

Enforces all §7 & Programme I split rules:
  - Only the 11 permissive v0.6.1 configs are eligible for supervision census;
    `nemotron_cc_by_sa` is strictly excluded.
  - `computational_certs` is tracked for supervision census ONLY and strictly excluded
    from EI/search/Pillar-2/Pillar-3 statement pools.
  - `numina_competition_family_holdout == True` is excluded (nulls treated as False).
  - Protected benchmarks (`miniF2F`, `PutnamBench`, `dev710`) and Robert's panels
    (`panel_256`, `panel_512`, `fresh_512`) are excluded by private hash/name filter sets.
  - Never assumes raw ATOM ordinal concatenation equals a replayable trajectory:
    explicitly flags shortened heads (`have`/`suffices`/`obtain`/`let` whose after-state
    already contains the introduced binder), compound tactics (`;`, `<;>`, multiline blocks),
    null after-states (`mathlib`), and focus changes.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

PERMITTED_V061_CONFIGS: Tuple[str, ...] = (
    "goedel_v2",
    "stp_lean",
    "nemotron_cc_by",
    "lwm_filtered",
    "numina",
    "mathlib",
    "research_libs",
    "formalpedia_core",
    "workbook",
    "left_to_solve",
    "computational_certs",
)
EI_EXCLUDED_CONFIGS: Set[str] = {"computational_certs", "nemotron_cc_by_sa"}
EXCLUDED_CONFIGS: Set[str] = {"nemotron_cc_by_sa"}

_HEAD_INTRO_RE = re.compile(
    r"^\s*(?:have|suffices|obtain|let)\s+([A-Za-z_][\w']*)\b"
)
_COMPOUND_RE = re.compile(r"(?:<;>|;\s*\S|\n)")


def length_stratum(n_actions: int) -> str:
    if n_actions <= 0:
        return "0"
    if n_actions == 1:
        return "1"
    if n_actions <= 3:
        return "2-3"
    if n_actions <= 7:
        return "4-7"
    return "8+"


def is_compound_tactic(tactic: str) -> bool:
    """Detect compound/multiline tactics that can hide multiple proof steps inside one action."""
    s = tactic.strip()
    if not s:
        return False
    return bool(_COMPOUND_RE.search(s))


def extract_head_intro_name(tactic: str) -> Optional[str]:
    """Return introduced binder name for `have`/`suffices`/`obtain`/`let` heads, else None."""
    m = _HEAD_INTRO_RE.match(tactic.strip())
    return m.group(1) if m else None


def is_shortened_head(tactic: str, state_after: Optional[str]) -> bool:
    """Detect shortened `have`/`suffices`/`obtain`/`let` heads whose source after-state already
    contains the introduced hypothesis (meaning the proof obligation was skipped in ATOM rows).
    """
    name = extract_head_intro_name(tactic)
    if not name or not state_after:
        return False
    # Check for binder line `name : ...` in hypotheses before `⊢`
    before_turnstile = state_after.split("⊢", 1)[0]
    return bool(re.search(rf"(?:^|\n)\s*{re.escape(name)}\s*:", before_turnstile))


def count_goals_in_state(state: Optional[str]) -> int:
    """Count open goals in a Lean pretty-printed state string (occurrences of `⊢`)."""
    if not state:
        return 0
    return state.count("⊢")


def detect_focus_change(state_before: Optional[str], state_after: Optional[str]) -> bool:
    """Heuristic focus-change detector: multi-goal transition or case tag switch."""
    if not state_before or not state_after:
        return False
    gb = count_goals_in_state(state_before)
    ga = count_goals_in_state(state_after)
    if gb > 1 or ga > 1:
        if gb != ga:
            return True
    cb = re.findall(r"(?:^|\n)case\s+([^\n]+)", state_before)
    ca = re.findall(r"(?:^|\n)case\s+([^\n]+)", state_after)
    return bool(cb and ca and cb[0] != ca[0])


def norm_sha256(text: str) -> str:
    """Normalized SHA-256 matching lvr_panel_exclusions_sha256_v1: sha256(s.strip().lower())."""
    return hashlib.sha256(text.strip().lower().encode("utf-8")).hexdigest()


def derive_family_key_hashes(
    rel_path: Optional[str] = None,
    decl_name: Optional[str] = None,
    family_id: Optional[str] = None,
) -> Set[str]:
    """Derive all normalized family key SHA-256 hashes per lvr_panel_exclusions_sha256_v1:
    stem without .lean, 2-level and 3-level '/' path prefixes, declaration namespace before
    first '.', plus explicit family_id if supplied.
    """
    keys: Set[str] = set()
    if family_id and family_id.strip():
        keys.add(family_id.strip())
    if rel_path and rel_path.strip():
        rp = rel_path.strip().replace("\\", "/")
        stem = rp[:-5] if rp.lower().endswith(".lean") else rp
        keys.add(stem)
        parts = [p for p in stem.split("/") if p]
        if len(parts) >= 2:
            keys.add("/".join(parts[:2]))
        if len(parts) >= 3:
            keys.add("/".join(parts[:3]))
    if decl_name and decl_name.strip():
        dn = decl_name.strip()
        if "." in dn:
            keys.add(dn.split(".", 1)[0])
        keys.add(dn)
    return {norm_sha256(k) for k in keys if k}


@dataclass(frozen=True)
class ExclusionFilter:
    """Private exclusion filter blocking protected benchmarks and Robert's panels.

    Supports both flat JSON lists and `lvr_panel_exclusions_sha256_v1` schema
    (top-level `pools` / `union_*` dicts containing `decl_sha256`, `rel_sha256`,
    `rel_decl_sha256`, `family_sha256`).
    """

    excluded_families: frozenset = frozenset()
    excluded_family_hashes: frozenset = frozenset()
    excluded_decl_hashes: frozenset = frozenset()
    excluded_rel_hashes: frozenset = frozenset()
    excluded_rel_decl_hashes: frozenset = frozenset()
    excluded_file_hashes: frozenset = frozenset()
    excluded_rel_paths: frozenset = frozenset()
    exclude_certs: bool = False

    @classmethod
    def from_json_files(cls, paths: Sequence[Path], exclude_certs: bool = False) -> "ExclusionFilter":
        fams: Set[str] = set()
        fam_h: Set[str] = set()
        decl_h: Set[str] = set()
        rel_h: Set[str] = set()
        reldecl_h: Set[str] = set()
        file_h: Set[str] = set()
        rels: Set[str] = set()

        def _ingest_bucket(obj: Mapping[str, object]) -> None:
            for k, target in (
                ("families", fams),
                ("family_sha256", fam_h),
                ("family_hashes", fam_h),
                ("theorem_family_sha256", fam_h),
                ("canonical_cluster_sha256", fam_h),
                ("decl_sha256", decl_h),
                ("decl_name_sha256", decl_h),
                ("decl_hashes", decl_h),
                ("rel_sha256", rel_h),
                ("file_path_sha256", rel_h),
                ("rel_hashes", rel_h),
                ("rel_decl_sha256", reldecl_h),
                ("file_line_sha256", reldecl_h),
                ("rel_decl_hashes", reldecl_h),
                ("file_sha256", file_h),
                ("file_hashes", file_h),
                ("rel_paths", rels),
            ):
                vals = obj.get(k)
                if isinstance(vals, list):
                    target.update(str(x) for x in vals)

        for p in paths:
            data = json.loads(Path(p).read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            _ingest_bucket(data)
            for k, v in data.items():
                if isinstance(v, dict):
                    if k == "pools":
                        for pool_obj in v.values():
                            if isinstance(pool_obj, dict):
                                _ingest_bucket(pool_obj)
                    elif k.startswith("union") or any(
                        fk in v for fk in ("decl_sha256", "rel_sha256", "family_sha256", "rel_decl_sha256")
                    ):
                        _ingest_bucket(v)
        return cls(
            excluded_families=frozenset(fams),
            excluded_family_hashes=frozenset(fam_h),
            excluded_decl_hashes=frozenset(decl_h),
            excluded_rel_hashes=frozenset(rel_h),
            excluded_rel_decl_hashes=frozenset(reldecl_h),
            excluded_file_hashes=frozenset(file_h),
            excluded_rel_paths=frozenset(rels),
            exclude_certs=exclude_certs,
        )

    def is_eligible(
        self,
        config: str,
        family_id: str,
        numina_holdout: Optional[bool] = False,
        decl_sha256: Optional[str] = None,
        file_sha256: Optional[str] = None,
        rel_path: Optional[str] = None,
        decl_name: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """Return (eligible, reason)."""
        if config in EXCLUDED_CONFIGS or config not in PERMITTED_V061_CONFIGS:
            return False, "disallowed_config"
        if self.exclude_certs and config in EI_EXCLUDED_CONFIGS:
            return False, "cert_excluded_from_search"
        if bool(numina_holdout):
            return False, "numina_competition_family_holdout"
        if family_id in self.excluded_families:
            return False, "excluded_family"
        if decl_sha256 and decl_sha256 in self.excluded_decl_hashes:
            return False, "excluded_decl_hash"
        if file_sha256 and file_sha256 in self.excluded_file_hashes:
            return False, "excluded_file_hash"
        if rel_path and rel_path in self.excluded_rel_paths:
            return False, "excluded_rel_path"
        if self.excluded_decl_hashes and decl_name and norm_sha256(decl_name) in self.excluded_decl_hashes:
            return False, "excluded_decl_name_hash"
        if self.excluded_rel_hashes and rel_path and norm_sha256(rel_path) in self.excluded_rel_hashes:
            return False, "excluded_rel_hash"
        if self.excluded_rel_decl_hashes and rel_path and decl_name:
            if norm_sha256(f"{rel_path}::{decl_name}") in self.excluded_rel_decl_hashes:
                return False, "excluded_rel_decl_hash"
        if self.excluded_family_hashes:
            cand_fhashes = derive_family_key_hashes(rel_path=rel_path, decl_name=decl_name, family_id=family_id)
            if cand_fhashes & self.excluded_family_hashes:
                return False, "excluded_family_hash"
        return True, "ok"


def goal_state_to_theorem(goal: str, name: str = "pi_target") -> str:
    """Reconstruct a standalone Lean 4.37 / Mathlib theorem from a pretty-printed root goal state."""
    lines = [ln for ln in goal.splitlines() if ln.strip() and not ln.strip().startswith("case ")]
    t_idx = None
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("⊢"):
            t_idx = i
            break
    if t_idx is None:
        return ""
    ctx_lines = lines[:t_idx]
    tgt = "\n".join(lines[t_idx:]).lstrip()
    if tgt.startswith("⊢"):
        tgt = tgt[1:].strip()
    if not tgt:
        return ""
    merged: List[str] = []
    for ln in ctx_lines:
        if ln.startswith(" ") and merged:
            merged[-1] = merged[-1] + " " + ln.strip()
        else:
            merged.append(ln.strip())
    binders: List[str] = []
    let_eq_idx = 0
    for m in merged:
        if ":=" in m and ":" in m.split(":=", 1)[0]:
            lhs, rhs = m.split(":=", 1)
            vname, vty = lhs.split(":", 1)
            vn = vname.strip()
            vt = vty.strip()
            binders.append(f"({vn} : {vt})")
            binders.append(f"(_hlet_{let_eq_idx} : {vn} = {rhs.strip()})")
            let_eq_idx += 1
        elif ":" in m:
            lhs, rhs = m.split(":", 1)
            lhs_s = lhs.strip()
            rhs_s = rhs.strip()
            if lhs_s.startswith("inst") or lhs_s.startswith("_inst"):
                binders.append(f"[{rhs_s}]")
            else:
                binders.append(f"({lhs_s} : {rhs_s})")
    b_str = " ".join(binders)
    header = (
        "import Mathlib\n"
        "open scoped BigOperators Real Nat Classical Pointwise\n"
        "open Real Nat Finset Set Filter Topology Polynomial\n"
        "set_option maxHeartbeats 400000\n\n"
    )
    return f"{header}theorem {name} {b_str} : {tgt} := by\n  sorry\n"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class ProofSummary:
    config: str
    family_id: str
    n_actions: int
    n_shortened_heads: int
    n_compound_tactics: int
    n_null_after_states: int
    n_focus_changes: int
    cold_replayed: Optional[bool] = None
    cold_verified: Optional[bool] = None


def summarize_proof_steps(
    config: str,
    family_id: str,
    steps: Sequence[Mapping[str, Optional[str]]],
    cold_replayed: Optional[bool] = None,
    cold_verified: Optional[bool] = None,
) -> ProofSummary:
    """Summarize one proof's step list (each step has 'tactic', 'state_before', 'state_after')."""
    n_short = 0
    n_comp = 0
    n_null = 0
    n_focus = 0
    for st in steps:
        tac = (st.get("tactic") or "").strip()
        sb = st.get("state_before")
        sa = st.get("state_after")
        if is_shortened_head(tac, sa):
            n_short += 1
        if is_compound_tactic(tac):
            n_comp += 1
        if sa is None:
            n_null += 1
        if detect_focus_change(sb, sa):
            n_focus += 1
    return ProofSummary(
        config=config,
        family_id=family_id,
        n_actions=len(steps),
        n_shortened_heads=n_short,
        n_compound_tactics=n_comp,
        n_null_after_states=n_null,
        n_focus_changes=n_focus,
        cold_replayed=cold_replayed,
        cold_verified=cold_verified,
    )


def aggregate_census(summaries: Iterable[ProofSummary]) -> Dict[str, object]:
    """Produce §7-safe aggregate census counts (zero per-problem data)."""
    total_proofs = 0
    total_steps = 0
    short_steps = 0
    comp_steps = 0
    null_steps = 0
    focus_steps = 0
    proofs_with_short = 0
    proofs_with_comp = 0

    stratum_proofs: Counter = Counter()
    stratum_families: Dict[str, Set[str]] = defaultdict(set)
    stratum_verified_proofs: Counter = Counter()
    stratum_verified_families: Dict[str, Set[str]] = defaultdict(set)
    config_proofs: Counter = Counter()
    config_families: Dict[str, Set[str]] = defaultdict(set)
    all_families: Set[str] = set()
    cold_attempted = 0
    cold_verified = 0

    for s in summaries:
        total_proofs += 1
        total_steps += s.n_actions
        short_steps += s.n_shortened_heads
        comp_steps += s.n_compound_tactics
        null_steps += s.n_null_after_states
        focus_steps += s.n_focus_changes
        if s.n_shortened_heads > 0:
            proofs_with_short += 1
        if s.n_compound_tactics > 0:
            proofs_with_comp += 1
        st = length_stratum(s.n_actions)
        stratum_proofs[st] += 1
        stratum_families[st].add(s.family_id)
        config_proofs[s.config] += 1
        config_families[s.config].add(s.family_id)
        all_families.add(s.family_id)
        if s.cold_replayed is not None:
            cold_attempted += 1
            if s.cold_verified:
                cold_verified += 1
                stratum_verified_proofs[st] += 1
                stratum_verified_families[st].add(s.family_id)

    def _rate(num: int, den: int) -> float:
        return round(num / den, 6) if den > 0 else 0.0

    strata_order = ("1", "2-3", "4-7", "8+")
    return {
        "total_proofs": total_proofs,
        "independent_families": len(all_families),
        "total_steps": total_steps,
        "mean_actions_per_proof": _rate(total_steps, total_proofs),
        "shortened_head_step_rate": _rate(short_steps, total_steps),
        "shortened_head_proof_rate": _rate(proofs_with_short, total_proofs),
        "compound_tactic_step_rate": _rate(comp_steps, total_steps),
        "compound_tactic_proof_rate": _rate(proofs_with_comp, total_proofs),
        "null_after_state_step_rate": _rate(null_steps, total_steps),
        "focus_change_step_rate": _rate(focus_steps, total_steps),
        "cold_replay_attempted": cold_attempted,
        "cold_replay_verified": cold_verified,
        "cold_replay_yield": _rate(cold_verified, cold_attempted),
        "by_stratum": {
            st: {
                "proofs": stratum_proofs[st],
                "independent_families": len(stratum_families[st]),
                "cold_verified_proofs": stratum_verified_proofs[st],
                "cold_verified_families": len(stratum_verified_families[st]),
            }
            for st in strata_order
        },
        "ge4_proofs": stratum_proofs["4-7"] + stratum_proofs["8+"],
        "ge4_independent_families": len(stratum_families["4-7"] | stratum_families["8+"]),
        "ge4_cold_verified_families": len(stratum_verified_families["4-7"] | stratum_verified_families["8+"]),
        "by_config": {
            cfg: {
                "proofs": config_proofs[cfg],
                "independent_families": len(config_families[cfg]),
            }
            for cfg in sorted(config_proofs)
        },
    }
