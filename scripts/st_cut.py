"""Single-tactic pilot: cut a sampled tactic at its first top-level tactic boundary
(spec: reports/science_v2/programme_c/single_tactic_pilot_spec.md §2). Pure Python, no Lean call.

Text convention (training pairs and therefore samples): the first line starts at column 0 (the slice starts at the tactic),
later lines keep their absolute file indentation. So the first tactic's own column is unknown, and the rule works from
layout relative to the lines that follow.

cut(s) -> (prefix, was_cut). Scanning outside string literals and comments, at bracket depth 0 (( [ { ⟨ ⦃ ⟦):
  B3  on the first line, a `;` (not part of `<;>`) before any block opener on that line          -> cut at the `;`.
  Let L0 be the first line and L1 the next non-blank line.
  B1a if L0 is complete (ends at depth 0 and does not end with a block opener: by, =>, with, :=, do, then, else, from,
      fun-binder `↦`, or a lone `·`), and L1 does not start with a continuation token (`|`, at, using, with,
      generalizing, ⊢, a closing bracket or an infix operator)                                   -> cut before L1.
  B1b otherwise (L0 incomplete or opening a block) let Lj be the first later line at depth 0 that starts with a tactic keyword
      and not with a continuation token (lines before it continue the term). If the text before Lj ends with a block opener
      (or L0 is a `·` focus step), Lj starts the block, N = indent(Lj), and the first later such line with indent < N starts
      the next tactic -> cut before it; otherwise the term has ended and Lj is the next tactic -> cut before Lj.
  A line never starts a new tactic if the previous line ends with `,`, `:`, `<;>`, `←`, `<|`, `$` or an infix operator.
  New-tactic lines (B1a, B1b) must also start with a tactic keyword: the 147 first tokens that begin >= 20 v0.3.2 tactic-step
  pairs (st_cut_keywords.json, frozen) plus ·, case, next, focus; a first line ending in `:`, `,`, `←`, `<|`, `$` or an
  infix operator is incomplete.
  calc, conv(_lhs/_rhs) and match need no exemption: their steps / alternatives are block or `_`/`|` lines, so the
  construct is always kept whole and only a following tactic is cut. Exempt: first token `classical` (Lean parses
  `classical` + the rest of the block as one tactic): returned unchanged.
Validated against Lean's own parse (allTactics spans) on the v0.3.2 pairs: see the spec's validation table."""
import re

OPEN, CLOSE = "([{⟨⦃⟦", ")]}⟩⦄⟧"
EXEMPT = {"classical"}
import json as _json, os as _os
KW = set(_json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "st_cut_keywords.json"), encoding="utf-8"))) | {"·", "case", "next", "focus"}
INCOMPLETE_END = re.compile(r"(:|,|←|<\||\$|<;>|(?<!at )\*|[+\-/=<>≤≥≠∧∨→↔∣∘•^])\s*$")


def _kw_line(ln):
    t = ln.strip()
    tok = re.split(r"[\s\[\(⟨{]", t, maxsplit=1)[0]
    return tok in KW or t.startswith("·")
OPENER_END = re.compile(r"(\bby|=>|↦|\bwith|:=|\bdo|\bthen|\belse|\bfrom|^\s*·|\bfun\b[^=↦]*)\s*$")
CONT_START = re.compile(r"^\s*(\||at\b|using\b|with\b|generalizing\b|⊢|[)\]}⟩⦄⟧]|<\||\|>|\$|[+\-*/=<>≤≥≠∧∨→↔∣∘•^]|·\s*$)")
BLOCK_OPENER = re.compile(r"\bby\b|\bwith\b|\bdo\b|\bthen\b|\belse\b|=>")
FUN = re.compile(r"\bfun\b|λ")
SEQ_HEAD = re.compile(r"^\s*(all_goals|any_goals|try|repeat|repeat'|focus|first|iterate(\s+\d+)?|on_goal\s+\S+)\s*$")


def _cont_prev(body, q):
    """True if body line q continues the previous line's term (that line ends with `,`, `:`, `<;>` or an infix operator)."""
    prev = _strip_comment(body[q - 1][1]).rstrip()
    return bool(INCOMPLETE_END.search(prev)) and not OPENER_END.search(prev)


def _indent(line):
    return len(line) - len(line.lstrip(" "))


def _scan(s):
    """Per character: bracket depth before it and whether it is code (not in a string or comment)."""
    depth, code, d, i, n = [0] * len(s), [False] * len(s), 0, 0, len(s)
    in_str, block = False, 0
    while i < n:
        c = s[i]
        if in_str:
            depth[i] = d
            if c == "\\" and i + 1 < n:
                depth[i + 1] = d; i += 2; continue
            if c == '"':
                in_str = False
            i += 1; continue
        if block:
            depth[i] = d
            if s.startswith("/-", i):
                block += 1; depth[i + 1] = d; i += 2; continue
            if s.startswith("-/", i):
                block -= 1; depth[i + 1] = d; i += 2; continue
            i += 1; continue
        if c == '"':
            depth[i] = d; in_str = True; i += 1; continue
        if s.startswith("/-", i):
            depth[i] = d; block = 1; i += 1; continue
        if s.startswith("--", i):
            j = s.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                depth[k] = d
            i = j; continue
        depth[i], code[i] = d, True
        if c in OPEN:
            d += 1
        elif c in CLOSE:
            d = max(0, d - 1)
        i += 1
    return depth, code


def _strip_comment(line):
    k = line.find("--")
    return line if k < 0 else line[:k]


def cut(s):
    if not s.strip():
        return s, False
    first_tok = re.split(r"[\s(\[]", s.strip(), maxsplit=1)[0]
    if first_tok in EXEMPT:
        return s, False
    depth, code = _scan(s)
    nl = s.find("\n")
    end0 = len(s) if nl < 0 else nl
    # B3: ';' on the first line before any block opener
    seen_opener = s.lstrip().startswith("·")
    in_fun = False                      # `fun x =>` / `fun x ↦` is a term binder, not a tactic block
    for i in range(end0):
        if not code[i] or depth[i] != 0:
            continue
        if FUN.match(s, i):
            in_fun = True
        elif BLOCK_OPENER.match(s, i):
            if s.startswith("=>", i) and in_fun:
                in_fun = False
            else:
                seen_opener = True
        if s[i] == ";" and not seen_opener and not s.startswith("<;>", max(0, i - 2)) and not s.startswith("<;>", max(0, i - 1)):
            return s[:i].rstrip(), True
    if nl < 0:
        return s, False
    # line table: (start offset, text) for every line after the first
    lines, off = [], nl + 1
    for ln in s[nl + 1:].split("\n"):
        lines.append((off, ln)); off += len(ln) + 1
    body = [(o, ln) for o, ln in lines if ln.strip() and code[o + _indent(ln)]]   # drop blank and comment-only lines
    if not body:
        return s, False
    d_end0 = depth[nl]                  # bracket depth after the first line (depth before its newline)
    L0 = _strip_comment(s[:end0]).rstrip()
    complete = (d_end0 == 0 and not OPENER_END.search(L0) and not SEQ_HEAD.match(L0) and not INCOMPLETE_END.search(L0)
                and not L0.lstrip().startswith("·"))
    o1, l1 = body[0]
    if complete:
        if depth[o1 + _indent(l1)] == 0 and not CONT_START.match(l1) and _kw_line(l1):
            return s[:o1 - 1].rstrip(), True
        N = _indent(l1)                 # a continuation line: the tactic's body column
        for q, (o, ln) in enumerate(body[1:], 1):
            k = o + _indent(ln)
            if depth[k] == 0 and _indent(ln) < N and not CONT_START.match(ln) and _kw_line(ln) and not _cont_prev(body, q):
                return s[:o - 1].rstrip(), True
        return s, False
    # L0 is incomplete or opens a block: find the first tactic-keyword line at depth 0 (earlier lines continue the term)
    # L0 is incomplete or opens a block. Walk the body: lines continue the term until either (a) a depth-0 line whose
    # preceding text ends with a block opener (that line starts the block; its indent is the body column N), or (b) a
    # depth-0 tactic-keyword line not continuing the previous line (the term has ended: that line is the next tactic).
    dot = L0.lstrip().startswith("·")
    j = None
    for i, (o, ln) in enumerate(body):
        if depth[o + _indent(ln)] != 0 or CONT_START.match(ln):
            continue
        prev = L0 if i == 0 else _strip_comment(body[i - 1][1]).rstrip()
        if OPENER_END.search(prev) or SEQ_HEAD.match(prev):
            j = i; break
        cont = (bool(INCOMPLETE_END.search(prev)) and not OPENER_END.search(prev))
        if _kw_line(ln) and not cont:
            if dot:                     # `· t` whose first line ended: this line is the focus block's body column
                j = i; break
            return s[:o - 1].rstrip(), True
    if j is None:
        return s, False
    N = _indent(body[j][1])             # first line of the opened block: its body column
    for q, (o, ln) in enumerate(body[j + 1:], j + 1):
        k = o + _indent(ln)
        if depth[k] == 0 and _indent(ln) < N and not CONT_START.match(ln) and _kw_line(ln) and not _cont_prev(body, q):
            return s[:o - 1].rstrip(), True
    return s, False


CASES = [  # (input, expected output, expected was_cut); file-slice convention: line 1 at column 0, later lines absolute
    ("simp", "simp", False),
    ("rw [a, b]", "rw [a, b]", False),
    ("rw [a,\n    b]", "rw [a,\n    b]", False),
    ("simp only [foo,\n      bar] at h", "simp only [foo,\n      bar] at h", False),
    ("intro x\n  exact h x", "intro x", True),
    ("constructor\n  · simp\n  · ring", "constructor", True),
    ("· simp\n    exact h", "· simp\n    exact h", False),
    ("· simp\n    exact h\n  · ring", "· simp\n    exact h", True),
    ("have h : a = b := by\n      simp\n    exact h", "have h : a = b := by\n      simp", True),
    ("have h : a = b := by\n      simp only [x]; exact y", "have h : a = b := by\n      simp only [x]; exact y", False),
    ("have h : a = b := by simp; ring", "have h : a = b := by simp; ring", False),
    ("induction n with\n    | zero => simp\n    | succ n ih =>\n      omega", "induction n with\n    | zero => simp\n    | succ n ih =>\n      omega", False),
    ("rcases h with ⟨x, hx⟩ | h\n  · exact x\n  · simp", "rcases h with ⟨x, hx⟩ | h", True),
    ("simp; ring", "simp", True),
    ("constructor <;> simp", "constructor <;> simp", False),
    ("refine ⟨?_, ?_⟩ <;> norm_num", "refine ⟨?_, ?_⟩ <;> norm_num", False),
    ("calc a = b := by simp\n    _ = c := h", "calc a = b := by simp\n    _ = c := h", False),
    ("conv_lhs => rw [h]\n  ring_nf", "conv_lhs => rw [h]", True),
    ("match h with\n  | .inl x => exact x\n  | .inr y => simp", "match h with\n  | .inl x => exact x\n  | .inr y => simp", False),
    ('simp [show "a;b" = x from rfl]', 'simp [show "a;b" = x from rfl]', False),
    ("exact foo -- comment; not a cut", "exact foo -- comment; not a cut", False),
    ("exact fun x => by\n    simp [x]", "exact fun x => by\n    simp [x]", False),
    ("simp only [mul_comm] at h\n    ⊢", "simp only [mul_comm] at h\n    ⊢", False),
    ("suffices h : p by\n      exact h.1\n    exact foo", "suffices h : p by\n      exact h.1", True),
    ("refine Quot.ext F (fun j x ↦ ?_)\n  rw [comp_apply]\n  change x = y", "refine Quot.ext F (fun j x ↦ ?_)", True),
    ("· ext; simp", "· ext; simp", False),
    ("have :\n      (f x) =\n        g x := by\n      ext x\n      rfl", "have :\n      (f x) =\n        g x := by\n      ext x\n      rfl", False),
    ("convert\n    (foo bar).comp\n      baz", "convert\n    (foo bar).comp\n      baz", False),
    ("exact pullback.lift (a i) (b _ _)\n      (by rw [c, d])", "exact pullback.lift (a i) (b _ _)\n      (by rw [c, d])", False),
    ("classical\n  have h := x\n  exact h", "classical\n  have h := x\n  exact h", False),
    ("have h :\n      a =\n        b := by\n    simp\n    ring\n  exact h", "have h :\n      a =\n        b := by\n    simp\n    ring", True),
    ("have h : a =\n      b\n  exact h", "have h : a =\n      b", True),
    ("all_goals\n    apply foo\n    simp\n  rfl", "all_goals\n    apply foo\n    simp", True),
    ("have := f (fun x => x⁻¹); dsimp at this", "have := f (fun x => x⁻¹)", True),
    ("have := f fun x => x⁻¹; dsimp at this", "have := f fun x => x⁻¹", True),
    ("case h => simp; ring", "case h => simp; ring", False),
    ("refine foo ?_\n  /- a comment\n  ending -/\n  exact bar", "refine foo ?_\n  /- a comment\n  ending -/", True),
    ("rw [mul_comm] at *\n  exact h", "rw [mul_comm] at *", True),
    ("conv_lhs => rw [a]\n  simp", "conv_lhs => rw [a]", True),
    ("conv =>\n    rhs\n    rw [a]\n  exact h", "conv =>\n    rhs\n    rw [a]", True),
    ("calc a = b := by simp\n    _ = c := by\n      ring\n  exact h", "calc a = b := by simp\n    _ = c := by\n      ring", True),
    ("calc a\n      _ = b := h1\n      _ = c := h2", "calc a\n      _ = b := h1\n      _ = c := h2", False),
    ("match h with\n  | .inl a => exact a\n  | .inr b => simp", "match h with\n  | .inl a => exact a\n  | .inr b => simp", False),
    ("match h with\n    | .inl a => exact a\n    | .inr b => simp\n  rfl", "match h with\n    | .inl a => exact a\n    | .inr b => simp", True),
    ("refine foo ?_ <;>\n    exact bar", "refine foo ?_ <;>\n    exact bar", False),
    ("cases i <;>\n    cases j <;>\n    simp\n  rfl", "cases i <;>\n    cases j <;>\n    simp", True),
    ("· simp_rw [a,\n      b]\n    exact x\n  rfl", "· simp_rw [a,\n      b]\n    exact x", True),
    ("induction n with\n  | zero => simp\n  | succ n ih =>\n    simp\n  exact h", "induction n with\n  | zero => simp\n  | succ n ih =>\n    simp", True),
]


def self_test():
    bad = []
    for s, want, wcut in CASES:
        got, c = cut(s)
        if (got, c) != (want, wcut):
            bad.append((s, got, c, want, wcut))
    return bad


if __name__ == "__main__":
    b = self_test()
    print("cases", len(CASES), "failures", len(b))
    for x in b:
        print(repr(x))
