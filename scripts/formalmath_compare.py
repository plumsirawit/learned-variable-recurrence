"""Aggregate-only diagnostics for the v0.3 census. Never grants eligibility.

Call compare() inside the existing private join. Supply one tuple per distinct
pair in the union of the four views, after origin/family reconciliation.
Each tuple contains the private pair key, four independent membership values
(True, False or None for unknown) and an iterable of remaining blocker classes
or None if incomplete. Keep reason names coarse and public. No identifiers
are returned. Recompute graph closure separately for real interventions.
"""
from collections import Counter
from itertools import combinations


def compare(rows, *, expected):
    seen = set()
    patterns, reasons, overlaps, sole = Counter(), Counter(), Counter(), Counter()
    incomplete = unclassified = 0
    for key, flags, blocks in rows:
        if not key or key in seen:
            raise ValueError("missing or repeated key")
        seen.add(key)
        flags = tuple(flags)
        if len(flags) != 4 or any(x is not None and type(x) is not bool for x in flags):
            raise ValueError("expected four independent tri-state memberships")
        patterns["".join("?" if x is None else str(int(x)) for x in flags)] += 1
        if flags[2] is not True or flags[3] is True:
            continue
        if blocks is None or flags[3] is None:
            incomplete += 1
            continue
        if isinstance(blocks, str):
            raise ValueError("expected a collection of reason classes")
        names = sorted(set(blocks))
        if not names:
            unclassified += 1
        reasons.update(names)
        overlaps.update(combinations(names, 2))
        if len(names) == 1:
            sole.update(names)
    if len(seen) != expected:
        raise ValueError("union size mismatch")
    views = []
    for i in range(4):
        views.append({v: sum(n for p, n in patterns.items() if p[i] == v)
                      for v in "10?"})
    return dict(union=len(seen), views=views, patterns=dict(patterns),
                c_outside_d=dict(incomplete=incomplete, unclassified=unclassified,
                                 gross=dict(reasons), sole=dict(sole),
                                 overlap=[[a, b, n] for (a, b), n in sorted(overlaps.items())]))


def cross_tab(total, screen, references, both):
    cells = dict(both=both, screen_only=screen - both,
                 references_only=references - both, neither=total - screen - references + both)
    if any(type(n) is not int or n < 0 for n in cells.values()):
        raise ValueError("inconsistent counts")
    return cells


if __name__ == "__main__":
    # 03:54 Zurich first cohort. The intersection uses the clean reader.
    print(cross_tab(32382, 31624, 3520, 3499))
