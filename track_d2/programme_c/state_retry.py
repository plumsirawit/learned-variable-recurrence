"""Programme C fault injection adapter. No policy, scoring or search loop."""

from .search_format import join_goals

# leanprover-community/repl 7cd717a5, REPL/Main.lean runProofStep.
LOST = "Unknown proof state."


class Handles:
    """One cache per search. Heap copies hold node IDs, never authoritative states."""

    def __init__(self):
        self.states = {}

    def bind(self, node, epoch, state):
        self.states[node] = (epoch, state)

    def lookup(self, node, epoch):
        current = self.states.get(node)
        return current[1] if current and current[0] == epoch else None

    def invalidate(self, epoch, state):
        self.states = {
            k: v for k, v in self.states.items() if v[0] == epoch and v[1] != state
        }


def _matches(goals, expected):
    try:
        return join_goals(goals) == expected
    except (TypeError, ValueError):
        return False


def _valid(state):
    return type(state) is int and state >= 0


def recover(
    repl,
    response,
    *,
    handles,
    node,
    fresh_prefix,
    root_goal,
    path,
    goal,
    tactic,
    room,
    counts
):
    """On exact handle loss, return (new parent, retry result) or (None, original).

    The caller supplies an uncached prefix rebuild returning (state, goals)
    or None, enforces the hard timeout, and looks up every node before use.
    Call once per original candidate. Never sample during recovery.
    """
    if response != {"error": LOST}:
        return None, response
    counts["state_lost"] += 1

    def failed():
        counts["unresolved"] += 1
        return None, response

    epoch = repl.n_restarts
    lost = handles.lookup(node, epoch)
    if not _valid(lost):
        return failed()
    handles.invalidate(epoch, lost)
    if not room():
        return failed()
    counts["rebuilds"] += 1
    root = fresh_prefix()
    if root is None:
        return failed()
    state, goals = root
    epoch = repl.n_restarts
    if not _valid(state) or not _matches(goals, root_goal):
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
            or not _valid(state)
            or not goals
        ):
            return failed()
    if not _matches(goals, goal) or not room():
        return failed()
    counts["retry_calls"] += 1
    result = repl.tactic(state, tactic)
    if repl.n_restarts != epoch or result.get("error") in (
        LOST,
        "timeout",
        "repl exited",
    ):
        return failed()
    if "error" in result:
        counts["retry_tactic_error"] += 1
    elif not _valid(result.get("proofState")) or not isinstance(
        result.get("goals"), list
    ):
        return failed()
    else:
        counts["retry_ok"] += 1
    handles.bind(node, epoch, state)
    return state, result
