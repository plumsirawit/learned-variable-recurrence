#!/usr/bin/env python3
"""F2 (followons/F2_rename_shuffle_spec.md): sampling-time renaming of local names and hypothesis shuffling.

augment(goal, tac, rng) -> (goal', tac'). Pure text, deterministic given rng.
- Local names are the identifiers left of " : " on hypothesis lines (lines before the turnstile). Inaccessible names
  (containing the dagger mark) are never renamed. A name is renamed consistently in goal and tactic, on identifier
  boundaries only; an occurrence followed by "." (projection such as h.mp) is still renamed.
- A name is NOT renamed if it ever occurs preceded by "." (it may be a global field) or right after Type/Sort
  (universe clash).
- Fresh names come from a fixed pool and never collide with any identifier in goal or tactic.
- Shuffling: hypothesis entries (header line + indented continuation lines) are placed in a uniformly random
  topological order. Entry j must follow entry i if j mentions a name declared by i. "case" header and the
  turnstile part stay in place.
Run as a script for the unit checks (2,000 train rows): bijection, p=0 identity, determinism, idempotent parse."""
import re

# Lean 4 identifier characters (Lean.isLetterLike + isSubScriptAlnum): ASCII letters/digits _ ' ! ?, Greek and Coptic
# except lambda/Pi/Sigma, extended Greek, letterlike symbols, math script/fraktur/double-struck, subscripts.
# NOT superscripts (u⁻¹, x²) and NOT modifier letters (cᶜ): those end an identifier.
IDC = (r"[A-Za-z0-9_'!?\u0391-\u039F\u03A1\u03A4-\u03A9\u03B1-\u03BA\u03BC-\u03C9\u03CA-\u03FB\u1F00-\u1FFE"
       r"\u2100-\u214F\U0001D49C-\U0001D59F\u2080-\u2089\u2090-\u209C\u1D62-\u1D6A\u2C7C]")
IDENT = re.compile(rf"(?<!{IDC}){IDC}+(?!{IDC})")
DAG = "\u271D"
DEPID = re.compile(rf"(?<!{IDC}){IDC}+(?:{DAG}[\u2070-\u2079\u00B2\u00B3\u00B9]*)?(?!{IDC})")   # names incl. x✝¹
ARROWS = "\u2192\u21AA\u2243\u2295\u2245\u2964\u27F6\u21A0\u2297"
NAMED = re.compile(r"\s*:=")
POOL = [c for c in "abcdefgkmnpqrstuvwxyz"] + [f"h{i}" for i in range(1, 200)] + [f"x{i}" for i in range(1, 200)]


def _split(goal):
    """-> (head lines [case ...], hyp entries [list of lines], tail lines [turnstile ...]) or None if unparsable."""
    lines = goal.split("\n")
    head = []
    i = 0
    while i < len(lines) and lines[i].startswith("case "):
        head.append(lines[i]); i += 1
    entries = []
    while i < len(lines) and not lines[i].startswith("\u22A2"):
        ln = lines[i]
        if ln.startswith(" ") or ln.startswith("\t"):
            if not entries:
                return None
            entries[-1].append(ln)
        else:
            if " : " not in ln:
                return None
            entries.append([ln])
        i += 1
    if i == len(lines):
        return None
    return head, entries, lines[i:]


def _names(entry):
    lhs = entry[0].split(" : ", 1)[0]
    return lhs.split()


def augment_windowed(goal, tac, rng, tac_max, **kw):
    """Rev 4 (31 Dec, F2 fix): augment, then re-apply the trainer's tactic window rule. The trainer drops rows whose
    tactic exceeds TAC_MAX (train_tacgen.load) and never truncates a tactic; renaming can lengthen a tactic past it
    (Zahedi check-in 897: 1,406 > 1,394 positions). An over-length augmented row falls back to its unaugmented
    (goal, tac) pair, both together. No extra rng draws, so the data order and later draws are unchanged.
    The goal needs no check: encode() keeps its last GOAL_MAX characters, the same rule as unaugmented rows.
    Returns (goal', tac', fell_back)."""
    g2, t2 = augment(goal, tac, rng, **kw)
    if len(t2) > tac_max:
        return goal, tac, True
    return g2, t2, False


def augment(goal, tac, rng, p=0.5, rename=True, shuffle=True):
    if rng.random() >= p:
        return goal, tac
    sp = _split(goal)
    if sp is None:
        return goal, tac
    head, entries, tail = sp
    if shuffle and len(entries) > 1:
        decl = [set(_names(e)) for e in entries]
        body = [set(DEPID.findall("\n".join(e)[len(e[0].split(" : ", 1)[0]):])) for e in entries]
        loc = set().union(*decl)
        owner = {n: i for i, d in enumerate(decl) for n in d}
        # reach[j]: locals j mentions, closed under "the type of a mentioned local mentions" (h : a • s = 1 reaches S
        # through s : S, so [Monoid S] must precede h)
        reach = []
        for j in range(len(entries)):
            seen, todo = set(), list(body[j] & loc)
            while todo:
                n = todo.pop()
                if n in seen:
                    continue
                seen.add(n); todo.extend((body[owner[n]] & loc) - seen)
            reach.append(seen)
        inst = [all(DAG in n for n in decl[i]) for i in range(len(entries))]   # instances / inaccessible entries
        # structural entries: instances, and entries whose type head is capitalised (named instances such as
        # hα : Archimedean α, Fact, structures). Their locals may be used implicitly by later entries.
        heads = [IDENT.findall(e[0].split(" : ", 1)[1] if " : " in e[0] else "")[:1] for e in entries]
        struct = [inst[i] or bool(heads[i] and heads[i][0][:1].isupper()) for i in range(len(entries))]
        # j follows i (i < j) if j mentions a name i declares, or i is structural and j reaches a local that i's type
        # mentions, or both are inaccessible entries (dagger numbering keeps its order)
        deps = [{i for i in range(j) if decl[i] & body[j] or (struct[i] and body[i] & loc & (reach[j] | decl[j]))
                 or (inst[i] and inst[j])} for j in range(len(entries))]
        placed, order = set(), []
        while len(order) < len(entries):
            ready = [j for j in range(len(entries)) if j not in placed and deps[j] <= placed]
            j = rng.choice(ready); placed.add(j); order.append(j)
        entries = [entries[j] for j in order]
    g2 = "\n".join(head + ["\n".join(e) for e in entries] + tail)
    if not rename:
        return g2, tac
    text = g2 + "\n" + tac
    locs = []
    for e in entries:
        for n in _names(e):
            if DAG in n or n in locs or not IDENT.fullmatch(n):
                continue
            if re.search(rf"\.{re.escape(n)}(?!{IDC})", text) or re.search(rf"(Type|Sort) {re.escape(n)}(?!{IDC})", text):
                continue
            if re.search(rf"[{ARROWS}]{re.escape(n)}(?!{IDC})", text):     # notation suffix: G →g G', ⊕g, ≃o
                continue
            locs.append(n)
    if not locs:
        return g2, tac
    used = set(IDENT.findall(text))
    free = [x for x in POOL if x not in used]
    rng.shuffle(free)
    if len(free) < len(locs):
        return g2, tac
    mp = dict(zip(locs, free))
    def rep(m):
        x = m.group(0)
        if x in mp and NAMED.match(m.string, m.end()) and re.search(r"\(\s*$", m.string[:m.start()]):
            return x                                 # named argument (t := ...): the lemma's parameter name stays
        return mp.get(x, x)
    sub = lambda s: IDENT.sub(rep, s)
    return sub(g2), sub(tac)


def _checks(n=2000):
    import gzip, itertools, json, random
    rows = [json.loads(l) for l in itertools.islice(gzip.open("/tmp/lvr-spongn/mathlib_ds/train.jsonl.gz", "rt"), n)]
    r0 = random.Random(5)
    assert all(augment(r["goal"], r["tactic"], r0, p=0.0) == (r["goal"], r["tactic"]) for r in rows), "p=0 identity"
    a = [augment(r["goal"], r["tactic"], random.Random(i), p=1.0) for i, r in enumerate(rows)]
    b = [augment(r["goal"], r["tactic"], random.Random(i), p=1.0) for i, r in enumerate(rows)]
    assert a == b, "determinism"
    changed = parsed = 0
    for r, (g, t) in zip(rows, a):
        sp, sp2 = _split(r["goal"]), _split(g)
        parsed += sp is not None
        changed += (g, t) != (r["goal"], r["tactic"])
        assert (sp is None) == (sp2 is None), "parse stability"
        if sp is not None:
            assert len(sp[1]) == len(sp2[1]) and sp2[2][0].startswith("\u22A2"), "entry count / turnstile"
            assert len(g.split("\n")) == len(r["goal"].split("\n")), "line count"
    # bijection on rename-only: the token sequences must align one-to-one with a consistent injective map
    for i, r in enumerate(rows):
        if ":=" in r["tactic"]:
            continue                                  # named arguments keep the parameter name (not a bijection)
        g, t = augment(r["goal"], r["tactic"], random.Random(i), p=1.0, shuffle=False)
        s0, s1 = r["goal"] + "\n" + r["tactic"], g + "\n" + t
        t0, t1 = IDENT.split(s0), IDENT.split(s1)
        assert t0 == t1, "non-identifier text unchanged"
        fw, bw = {}, {}
        for x, y in zip(IDENT.findall(s0), IDENT.findall(s1)):
            assert fw.setdefault(x, y) == y and bw.setdefault(y, x) == x, "bijection"
    print(json.dumps({"rows": len(rows), "parsed": parsed, "changed_p1": changed}))
    for r, (g, t) in list(zip(rows, a))[:3]:
        print("---\n" + r["goal"][:300] + "\nTAC " + r["tactic"] + "\n=>\n" + g[:300] + "\nTAC " + t)


if __name__ == "__main__":
    _checks()
