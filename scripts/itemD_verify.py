"""Item D verification (prereg reports/science_v2/programme_s/itemD_teacher_scaffold_prereg.md §4).

Extraction: the last ```lean4 / ```lean block; the statement (from the declaration name on, whitespace-normalized) must
appear followed by `:= by`; the body is the rest of that declaration. Syntactic gate: >= 2 top-level typed `have`,
no sorry/admit/native_decide/axiom. Gated bodies are substituted into their proof spans, all of a file at once, and
the file is compiled with `lake env lean` (fresh process, <= 8 in parallel). A rewrite verifies iff no error and no
sorry warning falls in its region (decl_line .. end of its new proof). The statement in the compiled file is always
the original one (only the proof span is replaced).

usage: python scripts/itemD_verify.py MODE SAMPLE GEN OUT [--only I,J,...] [--workers 8]
  MODE grouped : one compile per file with every gated rewrite of that file
  MODE single  : one compile per rewrite (calibration of the grouped check)
  MODE trivial : verified rewrites (from OUT of grouped) with every top-level lemma proof replaced by automation
"""
import sys, os, re, json, subprocess, tempfile, argparse, collections, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from ps0_measure import classify_stated, scan_depth0

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lvr.lean_repl import ENV, LEAN  # pinned toolchain env (ELAN_HOME, XDG_CACHE_HOME, PATH)
MATHLIB = f"{LEAN}/prover/.lake/packages/mathlib"
AUTO_TACS = ["simp", "omega", "linarith", "norm_num", "decide", "ring", "aesop", "positivity"]
AUTO = "by first | " + " | ".join(AUTO_TACS)


def auto_for(available):
    """Deviation (report): a tactic a file does not import cannot even parse there, and one unknown alternative breaks the
    whole `first | ...`; so each file's combinator keeps the prereg order but only the tactics available in that file."""
    return "by first | " + " | ".join(t for t in AUTO_TACS if t in available)


def probe_available(file):
    src = open(f"{MATHLIB}/{file}", encoding="utf-8").read().rstrip("\n")
    n0 = src.count("\n") + 1
    ex = "".join(f"\n\nexample : True := by first | {t} | trivial" for t in AUTO_TACS)
    out, rc, dt = compile_text(src + ex + "\n")
    bad = set()
    for m in MSG.finditer(out):
        ln = int(m.group(1))
        k = (ln - n0 - 2) // 2
        if ln > n0 and 0 <= k < len(AUTO_TACS) and m.group(3) == "error":
            bad.add(AUTO_TACS[k])
    return [t for t in AUTO_TACS if t not in bad], dt
FORBID = re.compile(r"\b(sorry|admit|native_decide)\b|^\s*axiom\b", re.M)
BLOCK = re.compile(r"```(?:lean4|lean)[^\n]*\n(.*?)```", re.S)
DECL_KW = re.compile(r"\b(theorem|lemma|instance|def|abbrev|example)\b\s*")


def indent(l):
    return len(l) - len(l.lstrip(" "))


def steps_of(lines):
    """Top-level steps of a tactic body: (first_line_idx, last_line_idx) at the minimum indentation."""
    nb = [i for i, l in enumerate(lines) if l.strip()]
    if not nb:
        return [], 0
    m = min(indent(lines[i]) for i in nb)
    starts = [i for i in nb if indent(lines[i]) == m]
    out = []
    for k, s in enumerate(starts):
        e = (starts[k + 1] if k + 1 < len(starts) else len(lines)) - 1
        while e > s and not lines[e].strip():
            e -= 1
        out.append((s, e))
    return out, m


def is_typed_have(text):
    cls, stmt = classify_stated(text)
    return cls == "stated_have" and re.match(r"\s*(have|haveI)\b", text) is not None and bool(stmt)


def extract(r, out):
    """-> (category, body_lines or None)."""
    blocks = BLOCK.findall(out)
    if not blocks:
        return "no_code_block", None
    code = blocks[-1]
    st = r["statement"]
    m = DECL_KW.search(st)
    core = st[m.end():] if m else st
    toks = core.split()
    if not toks:
        return "statement_changed", None
    rx = re.compile(r"\s+".join(re.escape(t) for t in toks) + r"\s*:=\s*by\b")
    mm = None
    for mm in rx.finditer(code):
        pass
    if mm is None:
        return "statement_changed", None
    ls = code.rfind("\n", 0, mm.start()) + 1
    decl_ind = indent(code[ls:])
    rest = code[mm.end():].split("\n")
    first, body = rest[0], []
    for l in rest[1:]:
        if l.strip() and indent(l) <= decl_ind:
            break
        body.append(l)
    while body and not body[-1].strip():
        body.pop()
    nb = [l for l in body if l.strip()]
    if first.strip():  # tactics on the `by` line: put them first at the body's indentation
        bi = min((indent(l) for l in nb), default=decl_ind + 2)
        body = [" " * bi + first.strip()] + body
    if not [l for l in body if l.strip()]:
        return "empty_body", None
    text = "\n".join(body)
    if FORBID.search(text):
        return "forbidden_tokens", None
    st_, _ = steps_of(body)
    nh = sum(1 for s, e in st_ if is_typed_have("\n".join(body[s:e + 1])))
    if nh < 2 and not os.environ.get("ITEMD_TEST_NOGATE"):  # test switch for the identity self-test only
        return "lt2_have", None
    return "gated", body


def reindent(body, col):
    nb = [l for l in body if l.strip()]
    m = min(indent(l) for l in nb)
    return [(" " * (col + indent(l) - m) + l.lstrip(" ")) if l.strip() else "" for l in body]


def first_tactic_col(r, src_lines):
    (l1, c1) = r["by_start"]
    p = r["proof"].split("\n")
    if p[0].strip() != "by":
        return indent(src_lines[r["decl_line"] - 1]) + 2
    for l in p[1:]:
        if l.strip():
            return indent(l)
    return indent(src_lines[r["decl_line"] - 1]) + 2


BYLINE = {}  # key -> new-file line of the substituted `by` (set by build; read in trivial mode, same thread)


def attached_start(L, decl_line):
    """First line of the declaration including directly attached `@[...]` attribute lines and a `/-- ... -/` docstring."""
    d0 = decl_line
    while d0 > 1:
        t = L[d0 - 2].strip()
        if t.startswith("@["):
            d0 -= 1; continue
        if t.endswith("-/"):
            k = d0 - 2
            while k >= 0 and "/-" not in L[k]:
                k -= 1
            if k >= 0:
                d0 = k + 1; continue
        break
    return d0


def build(file, items):
    """items: list of (key, sample_row, body_lines). Returns (text, {key: (start_line, end_line)}) 1-based, new file."""
    src = open(f"{MATHLIB}/{file}", encoding="utf-8").read()
    L = src.split("\n"); cum = [0]
    for l in L:
        cum.append(cum[-1] + len(l) + 1)
    items = sorted(items, key=lambda x: tuple(x[1]["by_start"]))
    pieces, pos, regions, line = [], 0, {}, 1
    for key, r, body in items:
        a = cum[r["by_start"][0] - 1] + r["by_start"][1]
        b = cum[r["by_end"][0] - 1] + r["by_end"][1]
        assert src[a:a + 2] == "by" and pos <= a
        pre = src[pos:a]
        line += pre.count("\n")
        d0 = attached_start(L, r["decl_line"])           # include attributes / docstring: Lean reports e.g.
        by_line = line                                   # `declaration uses sorry` at the attribute line
        start = line - (r["by_start"][0] - d0)
        new = "by\n" + "\n".join(reindent(body, first_tactic_col(r, L)))
        pieces += [pre, new]
        line += new.count("\n")
        regions[key] = (start, line)
        BYLINE[key] = by_line
        pos = b
    pieces.append(src[pos:])
    return "".join(pieces), regions


MSG = re.compile(r"\.lean:(\d+):(\d+): (error|warning):?([^\n]*)")


def compile_text(text):
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp/lvr-spongn/programme_s/itemD/tmp", delete=False) as f:
        f.write(text); fn = f.name
    t0 = time.time()
    try:
        p = subprocess.run(["lake", "env", "lean", fn], capture_output=True, text=True, cwd=f"{LEAN}/prover", env=ENV,
                           timeout=3600)
        out, rc = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired:
        out, rc = "", "timeout"
    os.unlink(fn)
    return out, rc, time.time() - t0


def classify_err(msg):
    if re.search(r"unknown (identifier|constant)", msg):
        return "lean_unknown_identifier"
    if "type mismatch" in msg:
        return "lean_type_mismatch"
    return "lean_other"


def judge(out, rc, regions):
    """-> ({key: None (verified) | category}, outside_error_count, first message per key)."""
    res = {k: None for k in regions}; outside = 0; msg1 = {}; omsg = []
    lines = out.split("\n")
    for m in MSG.finditer(out):
        ln, sev = int(m.group(1)), m.group(3)
        # the full message may continue on later lines; take the following line for classification
        tail = out[m.end():m.end() + 300]
        full = m.group(4) + " " + tail.split("\n")[0] if not m.group(4).strip() else m.group(4)
        if sev == "warning" and "sorry" not in full:
            continue
        hit = [k for k, (s, e) in regions.items() if s <= ln <= e]
        if not hit:
            outside += 1; omsg.append(f"{ln}: {full[:200]}"); continue
        for k in hit:
            if res[k] is None:
                res[k] = "sorry_warning" if sev == "warning" else classify_err(full + " " + tail[:200])
                msg1[k] = (full + " " + tail[:200])[:300]
    if rc == "timeout" or (rc != 0 and not MSG.search(out)):
        res = {k: "compile_failure" for k in regions}
    return res, outside, msg1, omsg[:5]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode"); ap.add_argument("sample"); ap.add_argument("gen"); ap.add_argument("out")
    ap.add_argument("--only", default=""); ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--grouped", default="", help="trivial mode: grouped results jsonl")
    a = ap.parse_args()
    os.makedirs("/tmp/lvr-spongn/programme_s/itemD/tmp", exist_ok=True)
    S = [json.loads(l) for l in open(a.sample)]
    G = {d["i"]: d for d in map(json.loads, open(a.gen))}
    only = {int(x) for x in a.only.split(",") if x} if a.only else set(G)
    rows = {}
    for i in sorted(only & set(G)):
        cat, body = extract(S[i], G[i]["out"])
        if cat == "no_code_block" and G[i].get("hit_cap"):
            cat = "no_code_block_hit_cap"
        rows[i] = {"i": i, "file": S[i]["file"], "decl_line": S[i]["decl_line"], "gate": cat, "body": body}
    jobs = []  # (label, file, [(key, r, body)])
    if a.mode == "grouped":
        byf = collections.defaultdict(list)
        for i, x in rows.items():
            if x["gate"] == "gated":
                byf[x["file"]].append((i, S[i], x["body"]))
        jobs = [(f, f, its) for f, its in byf.items()]
    elif a.mode == "single":
        jobs = [(str(i), x["file"], [(i, S[i], x["body"])]) for i, x in rows.items() if x["gate"] == "gated"]
    elif a.mode == "trivial":
        V = {d["i"]: d for d in map(json.loads, open(a.grouped)) if d.get("verified")}
        byf = collections.defaultdict(list)
        for i in sorted(set(V) & set(rows)):
            body = rows[i]["body"]
            st, m = steps_of(body)
            newb, k = list(body), 0
            spans = []
            for s, e in st:
                txt = "\n".join(body[s:e + 1])
                if not is_typed_have(txt):
                    continue
                cls, stmt = classify_stated(txt)
                # depth-0 `:=` after the type
                kw = re.match(r"\s*(have|haveI)\b", txt).end()
                j, _ = scan_depth0(txt[kw:], [":="])
                if j < 0:
                    continue
                head = txt[:kw + j] + ":= " + "{AUTO}"
                spans.append((s, e, head, k)); k += 1
            for s, e, head, kk in sorted(spans, reverse=True):
                hl = head.split("\n")
                newb[s:e + 1] = hl
            # lemma regions are computed after building; record line offsets within the body
            off, lem = 0, []
            for s, e, head, kk in sorted(spans):
                n = head.count("\n") + 1
                lem.append((kk, s - off, s - off + n - 1))
                off += (e - s + 1) - n
            byf[rows[i]["file"]].append((i, S[i], newb, lem))
        jobs = [(f, f, its) for f, its in byf.items()]

    def run(job):
        label, f, its = job
        text, regions = build(f, [(x[0], x[1], x[2]) for x in its])
        if a.mode == "trivial":
            avail, pdt = probe_available(f)
            auto = auto_for(avail)
            its = [(i, r, [l.replace("{AUTO}", auto) for l in b], lem) for i, r, b, lem in its]
            text, regions = build(f, [(x[0], x[1], x[2]) for x in its])
            by_lines = {k: BYLINE[k] for k in regions}
            sub = {}
            for i, r, b, lem in its:
                body_first = by_lines[i] + 1                 # line after the substituted `by`
                for kk, ls, le in lem:
                    sub[(i, kk)] = (body_first + ls, body_first + le)
            out, rc, dt = compile_text(text)
            res, outside, msg1, omsg = judge(out, rc, sub)
            return [{"i": i, "lemma": kk, "trivial": res[(i, kk)] is None, "fail": res[(i, kk)]}
                    for (i, kk) in sub] + [{"file": f, "available": avail, "probe_sec": pdt, "outside": outside, "outside_msgs": omsg, "sec": dt, "rc": str(rc)}]
        out, rc, dt = compile_text(text)
        res, outside, msg1, omsg = judge(out, rc, regions)
        return [{"i": i, "verified": res[i] is None, "fail": res[i], "msg": msg1.get(i)} for i in regions] + \
               [{"file": f, "outside": outside, "outside_msgs": omsg, "sec": dt, "rc": str(rc)}]

    with open(a.out, "w") as fo:
        if a.mode != "trivial":
            for i, x in rows.items():
                if x["gate"] != "gated":
                    fo.write(json.dumps({"i": i, "verified": False, "fail": x["gate"]}) + "\n")
        with ThreadPoolExecutor(a.workers) as ex:
            for recs in ex.map(run, jobs):
                for rr in recs:
                    fo.write(json.dumps(rr, ensure_ascii=False) + "\n")
                fo.flush()
    # gated bodies kept for the report (private)
    if a.mode == "grouped":
        with open(a.out.replace(".jsonl", "_bodies.jsonl"), "w") as fo:
            for i, x in rows.items():
                if x["gate"] == "gated":
                    fo.write(json.dumps({"i": i, "body": x["body"]}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
