"""Dev panel (710 keys, `file<TAB>decl_line`, Mathlib 0c200c9b) -> search targets for the bundle harness (4.37
re-baseline, Dante's answer (b)). The key file is read in place. Targets are private (mode 600); stdout gets
aggregates only.

Target text = the Mathlib file up to the key's declaration, then the declaration header with its proof replaced by
`by sorry`. Nothing after it is kept, so the target is the last declaration, as the bundle's mktemp requires.
- `lemma` -> `theorem` (a Mathlib synonym). Modifiers on the declaration line (`@[simp]`, `protected`, `private`,
  `nonrec`, ...) are kept, and `theorem` goes on its own line, so mktemp's line-anchored declaration regex finds it.
- Proof start: the first `:=` at bracket depth 0 after the declaration keyword whose next token is `by`. The panel
  holds only harness-v2 top-level `:= by` proofs. Comments and strings are skipped.
- mode "module" keeps the module header (`module`, `public import`; pe_search's 4.37 shim extends mktemp's import
  regex). mode "plain" converts it to a non-module file (`import`, `section`) for comparison.
  python3 -I pe_devpanel_targets.py KEYS MATHLIB_DIR OUT.jsonl MODE [--sample N]
"""
import json, os, random, re, sys

keys_p, M, out_p, mode = sys.argv[1:5]
sample = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else None
keys = [l.rstrip("\n").split("\t") for l in open(keys_p)]
if sample:
    keys = random.Random(7).sample(keys, sample)
KW = re.compile(r"\b(theorem|lemma)\b")


def proof_start(s, i):
    """Index of the top-level `:=` followed by `by`, scanning s from i; skips comments, strings and chars."""
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if s.startswith("--", i):
            i = s.find("\n", i); i = n if i < 0 else i; continue
        if s.startswith("/-", i):
            d, i = 1, i + 2
            while i < n and d:
                if s.startswith("/-", i): d += 1; i += 2
                elif s.startswith("-/", i): d -= 1; i += 2
                else: i += 1
            continue
        if c == '"':
            i += 1
            while i < n and s[i] != '"':
                i += 2 if s[i] == "\\" else 1
            i += 1; continue
        if c in "([{⟨⦃": depth += 1
        elif c in ")]}⟩⦄": depth -= 1
        elif depth == 0 and s.startswith(":=", i) and re.match(r":=\s*by\b", s[i:i + 40]):
            return i
        i += 1
    return -1


def header_fix(prefix):
    if mode == "module":
        return prefix
    out = []
    for ln in prefix.splitlines(keepends=True):
        st = ln.strip()
        if st == "module":
            continue
        ln = re.sub(r"^public (meta )?import ", lambda m: "import ", ln)
        ln = re.sub(r"^meta import ", "import ", ln)
        ln = re.sub(r"^(@\[expose\] )?public section", "section", ln)
        out.append(ln)
    return "".join(out)


HDR = re.compile(r"^\s*((public\s+)?(meta\s+)?import\s+\S+|module\s*$)")


def compact_header(s):
    """Put the header lines (`module`, imports) first and contiguous: blank and comment lines between import groups
    are dropped from the header region (mktemp treats only the leading contiguous run as the import block)."""
    L = s.splitlines(keepends=True)
    last = max((i for i, l in enumerate(L) if HDR.match(l)), default=-1)
    hdr = [l for l in L[:last + 1] if HDR.match(l)]
    body = [l for l in L[:last + 1] if not HDR.match(l) and l.strip() and not l.lstrip().startswith("--")]
    return "".join(hdr) + "".join(body) + "".join(L[last + 1:])


def strip_lead_comment(prefix):
    """Drop the copyright/docs block comments and blank lines before the first header line, so that the import
    block starts on line 1 as mktemp expects."""
    s = prefix.lstrip()
    while s.startswith("/-") and not s.startswith("/--"):
        j = s.find("-/")
        s = s[j + 2:].lstrip()
    return s


stats = {"keys": len(keys), "ok": 0, "no_keyword": 0, "no_proof_start": 0, "lemma_renamed": 0, "modifiers_split": 0}
rows = []
for f, dl in keys:
    src = open(os.path.join(M, f)).read()
    L = src.splitlines(keepends=True)
    k = int(dl) - 1
    pre, decl = "".join(L[:k]), "".join(L[k:])
    m = KW.search(L[k])
    if not m:
        stats["no_keyword"] += 1; continue
    ps = proof_start(decl, m.end())
    if ps < 0:
        stats["no_proof_start"] += 1; continue
    mods = L[k][:m.start()].rstrip()
    head = decl[m.end():ps].rstrip()
    stats["lemma_renamed"] += m.group(1) == "lemma"
    stats["modifiers_split"] += bool(mods.strip())
    text = compact_header(strip_lead_comment(header_fix(pre))) + (mods + "\n" if mods.strip() else "") + "theorem" + head + \
        " := by\n  sorry\n"
    name = re.match(r"\s*([^\s:{(\[]+)", head).group(1)
    rows.append({"rel": f"{f}:{dl}", "decl": name, "file": f, "decl_line": int(dl), "text": text})
    stats["ok"] += 1
fd = os.open(out_p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as fo:
    for r in rows: fo.write(json.dumps(r) + "\n")
print("DPTARGETS", json.dumps({"mode": mode, **stats}))
