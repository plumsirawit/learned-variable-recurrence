"""C1 diagnosis D2, declaration selection (Science spec 89d713a7, rules 1-4). Private outputs only.
Inputs: decl dumps (dump_decls.lean) and Mathlib/ source archives for the pin (train env) and post-pin (e06742a).
1. theorem / lemma / instance declarations at post proved by a tactic block (`:= by`)
2. fully qualified name absent at the pin (names as compiled; `_root_.` resolved by the compiler)
3. drop moves / renames: normalized statement text (signature up to `:=`, whitespace-normalized, name removed) seen at the pin
4. drop @[deprecated] and auto-generated declarations (internal names, no source range, or no matching source keyword)
Usage: d2_select.py PIN_DECLS.gz PIN_SRC.tar.gz POST_DECLS.gz POST_SRC.tar.gz OUT.json"""
import gzip, io, json, re, sys, tarfile, collections

KW = re.compile(r"^(?:\s*@\[[^\]]*\]\s*)*(?:\s*(?:private|protected|noncomputable|nonrec|scoped|local|public)\s+)*\s*"
                r"(theorem|lemma|instance)\b")
DOC = re.compile(r"^\s*/--.*?-/\s*", re.S)

def load_decls(p):
    return [json.loads(l) for l in gzip.open(p, "rt", encoding="utf-8")]

def load_src(p):
    out = {}
    with tarfile.open(p) as t:
        for m in t.getmembers():
            if m.isfile() and m.name.endswith(".lean"):
                out[m.name] = t.extractfile(m).read().decode("utf-8").split("\n")
    return out

def mod_file(m):
    return m.replace(".", "/") + ".lean"

def decl_text(lines, d):
    if d["l"] <= 0 or d["el"] < d["l"] or d["el"] > len(lines):
        return None
    return "\n".join(lines[d["l"] - 1:d["el"]])

def split_sig(text):
    """(keyword, signature-with-name, rest) or None: signature = text from keyword to the first ':=' """
    t = DOC.sub("", text, count=1)
    m = KW.match(t)
    if not m:
        return None
    i = t.find(":=", m.end())
    if i < 0:
        return None
    return m.group(1), t[m.end():i], t[i + 2:]

def norm_sig(sig, name):
    s = " ".join(sig.split())
    toks = s.split(" ", 1)
    short = name.split(".")[-1]
    if toks and toks[0] and (name.endswith(toks[0].replace("_root_.", "")) or toks[0].endswith(short)):
        s = toks[1] if len(toks) > 1 else ""
    return s

def info(decls, src):
    res = []
    for d in decls:
        if d["k"] not in ("thm", "inst") or d["x"]:
            continue
        lines = src.get(mod_file(d["m"]))
        if lines is None:
            continue
        txt = decl_text(lines, d)
        if txt is None:
            continue
        sp = split_sig(txt)
        res.append((d, sp))
    return res

pin_d, pin_src, post_d, post_src, out_p = sys.argv[1:6]
pin = load_decls(pin_d); post = load_decls(post_d)
pin_names = {d["n"] for d in pin}
C = collections.Counter(); C["pin_decls"] = len(pin); C["post_decls"] = len(post)
src_pin = load_src(pin_src)
pin_sigs = set()
for d, sp in info(pin, src_pin):
    if sp:
        pin_sigs.add(norm_sig(sp[1], d["n"]))
C["pin_signatures"] = len(pin_sigs); del src_pin
src_post = load_src(post_src)
sel = []
for d in post:
    if d["k"] not in ("thm", "inst"):
        continue
    C["post_thm_inst"] += 1
    if d["n"] in pin_names:
        C["drop_name_at_pin"] += 1; continue
    if d["d"]:
        C["drop_deprecated"] += 1; continue
    if d["x"] or d["l"] <= 0:
        C["drop_autogen_internal_or_norange"] += 1; continue
    lines = src_post.get(mod_file(d["m"]))
    txt = decl_text(lines, d) if lines else None
    sp = split_sig(txt) if txt else None
    if not sp:
        C["drop_autogen_no_source_keyword"] += 1; continue
    kw, sig, rest = sp
    if kw != "instance":
        tok = " ".join(sig.split()).split(" ", 1)[0].replace("_root_.", "")
        if not tok or not d["n"].endswith(tok):
            C["drop_autogen_name_mismatch"] += 1; continue
    if not re.match(r"\s*by(?=\s|$)", rest):
        C["drop_not_tactic_block"] += 1; continue
    if norm_sig(sig, d["n"]) in pin_sigs:
        C["drop_move_or_rename"] += 1; continue
    sel.append({"file": mod_file(d["m"]), "name": d["n"], "kind": kw, "l": d["l"], "el": d["el"]})
C["selected_decls"] = len(sel); C["selected_files"] = len({s["file"] for s in sel})
json.dump({"counts": C, "decls": sorted(sel, key=lambda s: (s["file"], s["l"]))}, open(out_p, "w"))
print(json.dumps(dict(C)))
