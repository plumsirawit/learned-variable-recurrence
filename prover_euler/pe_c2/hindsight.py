"""Hindsight-lemma extraction (C2 arm 2), reusing Programme S stage-0 rules (scripts/ps0_measure.py:
norm_target, the 'have h : T' <= 192 cap, the 1,200-char window).

Input: a verified proof as steps [(goals_before, tactic)] (goals_before = list of goal strings, Meta.ppGoal).
A hindsight candidate is an intermediate state k >= 1 whose first goal's target T differs from the parent
target and whose subproof took >= 2 steps (the number of goals did not fall below its level for at least two
further steps). The training pair is (parent goals, "have h : T") at the step where the subgoal first appeared,
kept only if every free identifier in T is bound at the parent (hypothesis names of the parent goal or not a
local name of the child goal), so the statement is meaningful at the parent. A Lean check hook can confirm
that the `have` elaborates at the parent before use.
"""
import re
CAP, WIN = 192, 1200
ID_RX = re.compile(r"[A-Za-z_\u0370-\u03ff\u1f00-\u1fff][A-Za-z0-9_'\u0370-\u03ff₀-₉!?]*")


def target_of(g):
    return g.rsplit("⊢", 1)[-1].strip() if "⊢" in g else g.strip()


def norm_target(g):
    t = re.sub(r"[✝⁰¹²³⁴⁵⁶⁷⁸⁹]", "", target_of(g))
    return " ".join(t.split())


def hyp_names(g):
    names = set()
    for ln in g.split("⊢", 1)[0].split("\n"):
        if " : " in ln:
            for n in ln.split(" : ", 1)[0].split():
                names.add(n.rstrip("✝"))
    return names


def extract(steps, lean_check=None):
    out = []
    if len(steps) < 3:
        return out
    parent_goals = steps[0][0]
    parent_t = norm_target(parent_goals[0]) if parent_goals else ""
    for k in range(1, len(steps)):
        goals = steps[k][0]
        if not goals:
            continue
        g0 = goals[0]
        if norm_target(g0) == parent_t:
            continue
        level = len(goals)
        span = 0
        for j in range(k, len(steps)):
            if j > k and len(steps[j][0]) < level:
                break
            span += 1
        if span < 2:
            continue
        T = target_of(g0)
        child_local = hyp_names(g0) - hyp_names(steps[k - 1][0][0] if steps[k - 1][0] else "")
        if any(n in child_local for n in ID_RX.findall(T)):
            continue
        cand = "have h : " + T
        if len(cand) > CAP:
            continue
        prev = steps[k - 1][0]
        if len("\n".join(prev)) > WIN:
            continue
        if lean_check is not None and not lean_check(prev, cand):
            continue
        out.append({"goals": prev, "tactic": cand, "step": k, "span": span})
    return out
