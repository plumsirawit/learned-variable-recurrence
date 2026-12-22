"""Programme C only. Join a REPL's already eligible formal goals before encoding."""
from ..cpu_budget import require
from ..f2_data import goal

GOAL_SEP = "\n"


def join_goals(goals):
    # Keep the replay boundary explicit. Empty goals mean termination, not a prompt.
    require(isinstance(goals, (tuple, list)) and goals)
    require(all(goal(g) and "\n\n" not in g and g.count("⊢") == 1 for g in goals))
    text = GOAL_SEP.join(goals)
    require(goal(text) and "\n\n" not in text)
    return text
