"""Depth distillation (C2 arm 3) for looped (R-LN) parents, with a matched counterpart for dense parents.

NOTE for Science: the frozen model code (track_d2/programme_c/model.py) evaluates R-LN arms at r = 3 in eval
mode and requires 1 <= r <= 6, so the draft's example r = 12 is not reachable without changing model code; the
largest available r is 6. `ranked_at_depth` evaluates at a chosen r by setting r_now under a train-mode context
with no dropout state change (the model has no dropout) and restores the mode afterwards.

Pairs: at a state, the verified step t (from a verified proof found with the high-r / high-k policy) becomes a
training target for the low-r / standard-k policy iff t is NOT among the low policy's top-k candidates.
Dense counterpart: the same rule with 'high' = sampling with a larger k (for example 64) at r fixed.
"""
import contextlib


@contextlib.contextmanager
def at_depth(model, r):
    assert 1 <= r <= 6, "model code caps R-LN depth at 6"
    was, old = model.training, model.r_now
    model.train(True); model.r_now = r
    try:
        yield model
    finally:
        model.r_now = old; model.train(was)


def distill_pairs(state_goals, verified_tactic, low_topk_tactics):
    norm = lambda s: " ".join(s.split())
    if norm(verified_tactic) in {norm(t) for t in low_topk_tactics}:
        return []
    return [{"goals": state_goals, "tactic": verified_tactic}]
