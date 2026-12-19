"""Root-only controls. A slate is ordered, with a stable ID for each occurrence."""
import math
import random
import re
import time

from prefix import sha

MENU = ("rfl", "assumption", "simp", "grind", "aesop")
SEED = 20261219


def build_slate(pairs, source):
    rows, first = [], {}
    for rank, (tactic, lp) in enumerate(pairs):
        if not isinstance(tactic, str) or (lp is not None and not math.isfinite(lp)):
            raise ValueError("invalid candidate")
        rows.append(dict(id=rank, rank=rank+1, source=source, tac=tactic, logp=lp,
                         duplicate_of=first.get(tactic)))
        first.setdefault(tactic, rank)
    return rows


def cpu_slate(key):
    rng = random.Random(sha(f"{SEED}/{key}"))
    draws = [rng.choice(MENU) for _ in range(2)]
    rows = build_slate([(t, None) for t in MENU + tuple(draws)], "fixed")
    for row in rows[len(MENU):]:
        row["source"] = "uniform_iid"
    return rows


def schedules(count):
    route = [3, 4] if count <= 10 else [4] if count <= 40 else [0]
    return {"c21": route, "aesop": [4], "fixed_grind_aesop": [3, 4],
            "fixed_rfl_grind": [0, 3], "uniform_same_cap": [5, 6][:len(route)]}


def replay(plans, outcomes):
    # No fabricated negative labels for unexecuted or failed infrastructure calls.
    results = {}
    for name, ids in plans.items():
        used = []
        for i in ids:
            r = outcomes[i]
            used.append(i)
            if r["verified"] or not r["observed"]:
                break
        results[name] = dict(plan=ids, used=used, verified=bool(outcomes[used[-1]]["verified"]),
                             observed=all(outcomes[i]["observed"] for i in used),
                             calls=sum(outcomes[i]["called"] for i in used),
                             lean_s=sum(outcomes[i]["lean_s"] for i in used),
                             verification_s=sum(outcomes[i]["verification_s"] for i in used))
    return results


def sample_policy(policy, key, goal, k, temp):
    """Future upstream hook. No weights, model calls or retrieval in the CPU pilot."""
    policy.ctx = key
    start = time.monotonic()
    pairs = list(policy.sample(goal, k, temp))
    elapsed = time.monotonic() - start
    return dict(requested=k, temperature=temp, generation_including_retrieval_s=elapsed,
                granularity="policy_returned", candidates=build_slate(pairs, "policy"))


def memoryless(rows, goal, lexical_names, budget, seed):
    """Plan before feedback. Rank each occurrence, including repeats, without outcomes."""
    if any(r["logp"] is None for r in rows) or budget < 1:
        raise ValueError("positive budget and actual model likelihoods required")
    allowed = set(lexical_names) | set(re.findall(r"[\w.']+", goal))

    def unknown(row):
        # A soft tie-break among plausible names, never a proof of inapplicability.
        names = re.findall(r"[A-Za-z_][\w.']*", row["tac"])[1:]
        return sum(name not in allowed for name in names)

    by_lp = sorted(rows, key=lambda r: (-r["logp"], r["rank"]))
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    return {name:[r["id"] for r in order[:budget]] for name,order in
            (("logp", by_lp), ("lexical_logp", sorted(by_lp, key=unknown)),
             ("uniform_permutation", shuffled))}
