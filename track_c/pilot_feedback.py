"""Offline H1/H2 interfaces. No model loading, new tactic dispatch or access to held-out data."""
import math
import random
from pilot_slate import build_slate, memoryless


def capture_draws(raw, *, requested, generation_s, retrieval_s, seed):
    """Use at a generator boundary before deduplication. Keep empty and truncated slots.

    Each draw has tac (possibly empty), logp, status and optionally token counts or decode ID.
    Status is emitted, empty, truncated or error. Only emitted text is eligible for replay.
    Generation and retrieval must be disjoint timers.
    """
    raw = [dict(r) for r in raw]
    if len(raw) != requested or requested <= 0:
        raise ValueError("missing raw generation slots")
    if not all(math.isfinite(v) and v >= 0 for v in (generation_s, retrieval_s)):
        raise ValueError("invalid generation costs")
    emitted = []
    for i, row in enumerate(raw):
        if row["status"] not in ("emitted", "empty", "truncated", "error"):
            raise ValueError("unknown generation status")
        if row["status"] == "emitted":
            if not row["tac"].strip() or row["logp"] is None:
                raise ValueError("missing emitted text or log probability")
            emitted.append((i, row))
    candidates = build_slate([(r["tac"], r["logp"]) for _, r in emitted], "generator")
    for c, (i, _) in zip(candidates, emitted):
        c["draw"] = i
    return dict(granularity="raw", raw=raw, requested=requested, candidates=candidates,
                generation_s=generation_s, retrieval_s=retrieval_s, seed=seed)


def fallback_plans(batch, goal, names, budget, seed, offset):
    """Precommit the same generator controls after any unresolved automation prefix.

    IDs in the combined outcome list begin at offset. An empty slate gives no additional calls.
    """
    plans = memoryless(batch["candidates"], goal, names, budget, seed)
    return {name:[offset + i for i in ids] for name,ids in plans.items()}


def feedback_prefix(slate, executed, mode, seed=0):
    """Expose only actual earlier attempts from this branch. Never pass the whole census.

    Irrelevant feedback uses an externally selected, disjoint training history via this same
    adapter. The caller owns the choice of donor. Shuffling permutes responses across inputs.
    """
    if mode not in ("memoryless", "explicit", "shuffled"):
        raise ValueError("unknown feedback mode")
    if mode == "memoryless":
        return []
    pairs = []
    for outcome in executed:
        i = outcome["id"]
        if i < 0 or i >= len(slate) or slate[i]["id"] != i or not outcome["called"]:
            raise ValueError("unexecuted or unaligned feedback")
        if outcome["verified"] or not outcome["observed"]:
            raise ValueError("branch already stopped")
        pairs.append(dict(tac=slate[i]["tac"], response=outcome["feedback"]))
    if mode == "shuffled":
        responses = [p["response"] for p in pairs]
        random.Random(seed).shuffle(responses)
        for p, response in zip(pairs, responses):
            p["response"] = response
    return pairs
