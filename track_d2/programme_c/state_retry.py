"""Programme C pre-freeze fault injection adapter. No policy, scoring or search loop."""

from .search_format import join_goals


def _matches(goals, expected):
    try:
        return join_goals(goals) == expected
    except (TypeError, ValueError):
        return False


def recover(repl, response, *, fresh_prefix, root_goal, path, goal, tactic, room, counts):
    """On exact handle loss, return (new parent, retry result) or (None, original).

    Caller supplies a forced, uncached prefix rebuild returning (state, goals)
    or None. It must invalidate sibling handles on an epoch change. The caller
    owns the hard timeout and all search limits. Never sample during recovery.
    """
    if response != {"error": "Unknown proof state"}:
        return None, response
    counts["lost"] += 1

    def failed():
        counts["unresolved"] += 1
        return None, response

    if not room():
        return failed()
    counts["rebuilds"] += 1
    root = fresh_prefix()
    if root is None:
        return failed()
    state, goals = root
    epoch = repl.n_restarts
    if type(state) is not int or state < 0 or not _matches(goals, root_goal):
        return failed()
    for step in path:
        if not room():
            return failed()
        counts["replay_calls"] += 1
        result = repl.tactic(state, step)
        state = result.get("proofState")
        goals = result.get("goals")
        if (
            repl.n_restarts != epoch
            or "error" in result
            or type(state) is not int
            or state < 0
            or not goals
        ):
            return failed()
    if not _matches(goals, goal) or not room():
        return failed()
    counts["retry_calls"] += 1
    result = repl.tactic(state, tactic)
    if repl.n_restarts != epoch or result.get("error") == "Unknown proof state":
        return failed()
    if "error" not in result and "proofState" not in result:
        return failed()
    counts["retried"] += 1
    return state, result
