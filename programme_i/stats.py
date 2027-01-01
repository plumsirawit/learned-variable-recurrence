"""Statistical analysis utilities for Programme I Stage 1 (paired McNemar, Holm-Bonferroni, family bootstrap)."""
from __future__ import annotations

import math
import random
from collections import defaultdict
from typing import Dict, List, Sequence, Tuple


def exact_mcnemar_p(a: int, b: int) -> float:
    """Two-sided exact McNemar p-value for discordant pair counts (a = first-only, b = comparator-only)."""
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def holm_bonferroni(p_values: Dict[str, float]) -> Dict[str, float]:
    """Holm-Bonferroni adjusted p-values preserving contrast names."""
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(items)
    adjusted: Dict[str, float] = {}
    running_max = 0.0
    for rank, (name, p) in enumerate(items):
        adj = min(1.0, p * (m - rank))
        running_max = max(running_max, adj)
        adjusted[name] = running_max
    return adjusted


def paired_family_bootstrap_ci(
    pairs: Sequence[Tuple[str, bool, bool]],
    n_boot: int = 10000,
    seed: int = 20270101,
    alpha: float = 0.05,
) -> Dict[str, object]:
    """Paired percentage-point difference and family-clustered bootstrap CI.

    Args:
        pairs: sequence of (family_id, arm_a_solved, arm_b_solved) across all pooled (seed, problem) trials.
    """
    if not pairs:
        return {
            "n_pairs": 0,
            "n_families": 0,
            "a_solved": 0,
            "b_solved": 0,
            "gained": 0,
            "lost": 0,
            "delta_pp": 0.0,
            "ci_low_pp": 0.0,
            "ci_high_pp": 0.0,
            "mcnemar_p": 1.0,
        }

    by_fam: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
    a_tot = b_tot = gained = lost = 0
    for fid, sa, sb in pairs:
        ia, ib = int(bool(sa)), int(bool(sb))
        by_fam[fid].append((ia, ib))
        a_tot += ia
        b_tot += ib
        if ia and not ib:
            gained += 1
        elif ib and not ia:
            lost += 1

    n = len(pairs)
    delta_pp = 100.0 * (gained - lost) / n

    # Pre-aggregate per family: (sum_diff, count)
    fam_stats = [(sum(a - b for a, b in rows), len(rows)) for rows in by_fam.values()]
    n_fams = len(fam_stats)
    rng = random.Random(seed)
    boots: List[float] = []
    for _ in range(n_boot):
        s_diff = 0
        s_cnt = 0
        for _ in range(n_fams):
            d, c = fam_stats[rng.randrange(n_fams)]
            s_diff += d
            s_cnt += c
        boots.append(100.0 * s_diff / s_cnt)
    boots.sort()
    lo_idx = max(0, int(math.floor((alpha / 2.0) * n_boot)))
    hi_idx = min(n_boot - 1, int(math.ceil((1.0 - alpha / 2.0) * n_boot)) - 1)

    return {
        "n_pairs": n,
        "n_families": n_fams,
        "a_solved": a_tot,
        "b_solved": b_tot,
        "a_rate_pct": round(100.0 * a_tot / n, 3),
        "b_rate_pct": round(100.0 * b_tot / n, 3),
        "gained": gained,
        "lost": lost,
        "delta_pp": round(delta_pp, 3),
        "ci_low_pp": round(boots[lo_idx], 3),
        "ci_high_pp": round(boots[hi_idx], 3),
        "mcnemar_p": exact_mcnemar_p(gained, lost),
    }
