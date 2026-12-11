"""Paired stratified bootstrap for macro exact-match differences."""
from __future__ import annotations

import numpy as np

BOOT_SEED, N_BOOT = 12345, 2000


def macro(em: np.ndarray, task: np.ndarray) -> float:
    return float(np.mean([em[task == t].mean() for t in np.unique(task)]))


def paired_bootstrap(em_a, em_b, task, diff, n_boot=N_BOOT, seed=BOOT_SEED) -> dict:
    """Macro EM difference a-b with 95% CI; resampling within task x difficulty strata."""
    em_a, em_b = np.asarray(em_a, float), np.asarray(em_b, float)
    rng = np.random.default_rng(seed)
    strata = [np.nonzero((task == t) & (diff == d))[0] for t in np.unique(task) for d in np.unique(diff[task == t])]
    tasks = np.unique(task)
    point = macro(em_a, task) - macro(em_b, task)
    boots = np.empty(n_boot)
    for i in range(n_boot):
        idx = np.concatenate([s[rng.integers(0, len(s), len(s))] for s in strata])
        ta, a, b = task[idx], em_a[idx], em_b[idx]
        boots[i] = np.mean([a[ta == t].mean() - b[ta == t].mean() for t in tasks])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"diff": point, "lo": float(lo), "hi": float(hi), "n_boot": n_boot, "seed": seed}
