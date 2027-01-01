"""Stage 0 Pillar 2: Counterfactual Continuation-Reversal Feasibility Harness.

Implements the bounded feasibility pilot from 2027-01-01_chatgpt_extension_note.md §2:
  - 64 eligible training roots (strictly disjoint families, excluding all protected panels)
  - 4 policy-ranked candidate tactics per root (ranking recorded before search)
  - 2 paired continuation seeds per executable candidate
  - 16 Lean calls per continuation (upper bound: 64 * 4 * 2 * 16 = 8,192 calls + checks/replay)
  - Separates parse_error, exec_error, budget_exhausted, infra_fault, verified.
  - Excludes incomplete infrastructure cases by a fixed pre-collection rule.
  - Measures raw reversal rate, seed-repeatable reversal rate, and wall-clock cost per reversal.

§7 compliance: per-root records stay in private scratch (mode 600); only aggregates enter git.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .driver_v2 import OutcomeClass


@dataclass(frozen=True)
class ContinuationTrial:
    """Outcome of running one continuation seed from a candidate's resulting state."""

    seed: int
    outcome: OutcomeClass
    lean_calls: int
    elapsed_s: float
    cold_verified: bool


@dataclass(frozen=True)
class CandidateSlateEntry:
    """One ranked candidate in a root's fixed candidate slate (rank 0 = top-ranked)."""

    rank: int  # 0-indexed rank assigned by frozen proposal policy BEFORE search
    proposal_logprob: float
    forecast_prob: Optional[float]  # optional completion forecast P(solve | s, a)
    executable: bool
    check_outcome: OutcomeClass  # 'verified' if 1-step closed, 'budget_exhausted' if open & legal, else error/infra
    check_elapsed_s: float
    continuations: Tuple[ContinuationTrial, ...] = ()
    tactic: str = ""  # private only (never emitted in public aggregates)

    def has_infra_fault(self) -> bool:
        if self.check_outcome == "infra_fault":
            return True
        return any(c.outcome == "infra_fault" for c in self.continuations)

    def solved_on_seed(self, seed: int) -> bool:
        if self.check_outcome == "verified":
            return True
        for c in self.continuations:
            if c.seed == seed:
                return c.cold_verified
        return False

    def exhausted_on_seed(self, seed: int) -> bool:
        if not self.executable or self.check_outcome == "verified":
            return False
        for c in self.continuations:
            if c.seed == seed:
                return (not c.cold_verified) and c.outcome == "budget_exhausted"
        return False


@dataclass(frozen=True)
class RootSlateResult:
    """All candidate-continuation records for one eligible training root."""

    root_id: str
    family_id: str
    candidates: Tuple[CandidateSlateEntry, ...]
    seeds: Tuple[int, ...] = (101, 102)

    def has_infra_fault(self) -> bool:
        return any(c.has_infra_fault() for c in self.candidates)


def find_reversals_for_root(root: RootSlateResult) -> Dict[str, object]:
    """Identify raw and seed-repeatable reversals for one root.

    Definition (2027-01-01_chatgpt_extension_note.md §2):
      A reversal occurs on seed `s` for executable pair `(i, j)` with `rank_i < rank_j`
      when the higher-ranked legal move `i` exhausts its continuation allowance (`budget_exhausted`)
      while the lower-ranked legal move `j` yields a cold-verified proof.
      A **repeatable reversal** is a pair `(i, j)` that reverses on ALL paired seeds.
    """
    if root.has_infra_fault():
        return {
            "excluded_infra": True,
            "seed_reversal_pairs": {},
            "any_seed_reversal": False,
            "repeatable_pairs": [],
            "has_repeatable_reversal": False,
        }

    exec_cands = sorted([c for c in root.candidates if c.executable], key=lambda c: c.rank)
    seed_pairs: Dict[int, List[Tuple[int, int]]] = {}
    for s in root.seeds:
        pairs: List[Tuple[int, int]] = []
        for idx_a, hi in enumerate(exec_cands):
            if not hi.exhausted_on_seed(s):
                continue
            for lo in exec_cands[idx_a + 1:]:
                if lo.solved_on_seed(s):
                    pairs.append((hi.rank, lo.rank))
        seed_pairs[s] = pairs

    if root.seeds:
        repeatable = sorted(set.intersection(*(set(seed_pairs[s]) for s in root.seeds)))
    else:
        repeatable = []
    any_rev = any(bool(v) for v in seed_pairs.values())
    return {
        "excluded_infra": False,
        "seed_reversal_pairs": seed_pairs,
        "any_seed_reversal": any_rev,
        "repeatable_pairs": repeatable,
        "has_repeatable_reversal": bool(repeatable),
    }


def aggregate_reversal_pilot(roots: Iterable[RootSlateResult]) -> Dict[str, object]:
    """Compute §7-safe aggregate reversal yield, failure breakdown, and wall-clock cost metrics."""
    n_roots_total = 0
    n_roots_excluded_infra = 0
    n_roots_clean = 0
    clean_families = set()
    roots_with_any_rev = 0
    roots_with_repeatable_rev = 0
    total_repeatable_pairs = 0
    total_any_seed_pairs = 0

    cand_outcomes: Counter = Counter()
    cont_outcomes: Counter = Counter()
    total_cands = 0
    executable_cands = 0
    total_lean_calls = 0
    total_wall_s = 0.0

    for r in roots:
        n_roots_total += 1
        for c in r.candidates:
            total_cands += 1
            cand_outcomes[c.check_outcome] += 1
            total_wall_s += c.check_elapsed_s
            total_lean_calls += 1  # candidate applicability check
            if c.executable:
                executable_cands += 1
            for ct in c.continuations:
                cont_outcomes[ct.outcome] += 1
                total_lean_calls += ct.lean_calls
                total_wall_s += ct.elapsed_s

        info = find_reversals_for_root(r)
        if info["excluded_infra"]:
            n_roots_excluded_infra += 1
            continue
        n_roots_clean += 1
        clean_families.add(r.family_id)
        if info["any_seed_reversal"]:
            roots_with_any_rev += 1
        if info["has_repeatable_reversal"]:
            roots_with_repeatable_rev += 1
        total_repeatable_pairs += len(info["repeatable_pairs"])
        union_pairs = set()
        for plist in info["seed_reversal_pairs"].values():
            union_pairs.update(plist)
        total_any_seed_pairs += len(union_pairs)

    def _rate(a: int, b: int) -> float:
        return round(a / b, 6) if b > 0 else 0.0

    return {
        "roots_total": n_roots_total,
        "roots_excluded_infra": n_roots_excluded_infra,
        "roots_clean": n_roots_clean,
        "clean_independent_families": len(clean_families),
        "candidates_total": total_cands,
        "candidates_executable": executable_cands,
        "executable_rate": _rate(executable_cands, total_cands),
        "roots_with_any_seed_reversal": roots_with_any_rev,
        "roots_with_repeatable_reversal": roots_with_repeatable_rev,
        "any_seed_reversal_root_rate": _rate(roots_with_any_rev, n_roots_clean),
        "repeatable_reversal_root_rate": _rate(roots_with_repeatable_rev, n_roots_clean),
        "reversal_persistence_rate": _rate(total_repeatable_pairs, total_any_seed_pairs),
        "repeatable_reversal_pairs": total_repeatable_pairs,
        "total_lean_calls": total_lean_calls,
        "total_wall_s": round(total_wall_s, 3),
        "sec_per_lean_call": round(total_wall_s / total_lean_calls, 4) if total_lean_calls > 0 else None,
        "sec_per_repeatable_reversal_root": (
            round(total_wall_s / roots_with_repeatable_rev, 3) if roots_with_repeatable_rev > 0 else None
        ),
        "candidate_outcome_counts": dict(sorted(cand_outcomes.items())),
        "continuation_outcome_counts": dict(sorted(cont_outcomes.items())),
    }
