"""Pilot N, CYC (spec ribeiro_pilotN_search_tricks_spec.md §3): canonical goals/states and the cycle rule.
canon(goal): drop the `case` tag line; remove inaccessible-name daggers and their superscript suffixes (h✝, x✝¹);
rename the context's hypothesis names, in order of appearance, to h1, h2, ... at token boundaries everywhere in the
goal; collapse whitespace. canon(state) = sorted tuple of canonical goals."""
import re

DAG = re.compile(r"✝[⁰¹²³⁴⁵⁶⁷⁸⁹]*")
IDC = r"[\w'₀-₉!?]"                                   # identifier continuation characters
HYP = re.compile(r"^(\S[^:]*?) : ")                   # 'x y : T' at column 0 (Meta.ppGoal context line)
NAME = re.compile(r"^[^\W\d][\w'₀-₉!?.]*$")


def canon_goal(g):
    lines = [l for l in g.split("\n") if not l.startswith("case ")]
    g = DAG.sub("", "\n".join(lines))
    names = []
    for l in g.split("\n"):
        if l.startswith("⊢"):
            break
        m = HYP.match(l)
        if m:
            for n in m.group(1).split():
                if NAME.match(n) and n not in names:
                    names.append(n)
    ren = {n: f"h{i + 1}" for i, n in enumerate(names)}
    if ren:                                             # one pass, longest names first, so h -> h1 never re-renames
        pat = re.compile(r"(?<![\w'.₀-₉])(" + "|".join(re.escape(n) for n in sorted(ren, key=len, reverse=True))
                         + r")(?!" + IDC + ")")
        g = pat.sub(lambda m: ren[m.group(1)], g)
    return " ".join(g.split())


def canon_state(goals):
    return tuple(sorted(canon_goal(x) for x in goals))


def is_cycle(path, new):
    """path = goal lists root .. n (n = the node the tactic was applied at, last); new = the open result state.
    (a) canon(new) equals canon of any state on the path, n included;
    (b) a goal of new that is not a goal of n equals a goal of any state on the path before n."""
    cn = canon_state(new)
    cpath = [canon_state(s) for s in path]
    if cn in cpath:
        return True
    at_n = set(cpath[-1])
    fresh = [g for g in cn if g not in at_n]
    earlier = set(g for s in cpath[:-1] for g in s)
    return any(g in earlier for g in fresh)
