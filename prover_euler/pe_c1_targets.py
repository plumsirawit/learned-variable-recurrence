"""Build C1 pool target files (private, mode 600) for the frozen driver harness — PROPOSAL, not yet approved.

For each pool row (file, decl, decl_line) at the pinned Mathlib 0c200c9b:
  * keep the source verbatim up to the target declaration (earlier decls, variables, opens, attributes and
    docstrings preceding the decl line);
  * keep the target header through its first top-level `:= by` and replace the proof with `sorry`; rows whose
    proof is not a single top-level `:= by` block (term proofs, `where`, pattern-matching `|`) are marked
    ineligible, as in the B2 harness v2 rule (scripts/m4_search.py);
  * drop everything after the target;
  * minimal normalisation so the UNCHANGED bundle mktemp.py can parse the shape:
      - drop the leading copyright/module-doc block and the `module` line,
      - `public import X` / `public meta import X` -> `import X`,
      - `@[expose] public section` / `public section` -> `section`,
      - the target's own keyword `lemma` -> `theorem` (a Mathlib macro for `theorem`), and modifiers/attributes on
        the target's own decl line are dropped (counts recorded).
Prints aggregate counts only. Usage: pe_c1_targets.py MATHLIB POOL OUT.jsonl
"""
import json, re, sys, collections
mathlib, pool, out = sys.argv[1:4]
C = collections.Counter()
HDR_MOD = re.compile(r"^\s*((?:@\[[^\]]*\]\s*)?(?:(?:private|protected|nonrec|noncomputable|public)\s+)*)(theorem|lemma)\b")
with open(out, "w") as f:
    for r in (json.loads(l) for l in open(pool)):
        src = open(f"{mathlib}/{r['file']}", encoding="utf-8").read().split("\n")
        k = r["decl_line"] - 1
        m = HDR_MOD.match(src[k]) if k < len(src) else None
        rec = {"rank": r["rank"], "role": r["role"], "rel": r["file"], "decl": r["decl"], "eligible": False}
        if not m:
            C["inelig:decl_line_not_theorem"] += 1; f.write(json.dumps(rec) + "\n"); continue
        # the target command ends before the next column-0 line that starts a new command/decl/comment block
        e = k + 1
        while e < len(src) and not (src[e][:1].strip() and not src[e].startswith((")", "]", "}"))):
            e += 1
        body = "\n".join(src[k:e])
        hm = re.search(r":=\s*by(?=\s|$)", body)
        head = body[:hm.end()] if hm else ""
        if not hm or re.search(r"\|\s*[^|]*=>", head) or re.search(r"\bwhere\b", head):
            C["inelig:not_single_top_level_by"] += 1; f.write(json.dumps(rec) + "\n"); continue
        if m.group(1).strip(): C["norm:target_modifiers_dropped"] += 1
        if m.group(2) == "lemma": C["norm:lemma_to_theorem"] += 1
        head = "theorem" + head[m.end():]
        pre = src[:k]
        i = 0  # drop leading comment block(s), blank lines and the module line
        while i < len(pre):
            s = pre[i].strip()
            if s.startswith("/-") and not s.startswith(("/--", "/-!")):
                while i < len(pre) and "-/" not in pre[i]: i += 1
                i += 1; continue
            if s == "" or s == "module": i += 1; continue
            break
        pre = pre[i:]
        norm = []
        for ln in pre:
            ln2 = re.sub(r"^(public\s+)?(meta\s+)?import\s+(all\s+)?", "import ", ln)
            ln2 = re.sub(r"^(@\[expose\]\s*)?public section\b", "section", ln2)
            C["norm:lines_changed"] += ln2 != ln
            norm.append(ln2)
        # hoist every import line into one contiguous leading block (mktemp scans only leading import lines)
        imps = [ln for ln in norm if re.match(r"^\s*import\s+\S+", ln)]
        rest = [ln for ln in norm if not re.match(r"^\s*import\s+\S+", ln)]
        if any(re.match(r"^\s*(public\s+|meta\s+)+import\b", ln) for ln in rest):
            C["inelig:unhandled_import_form"] += 1; f.write(json.dumps(rec) + "\n"); continue
        C["norm:imports_hoisted"] += any(ln.strip() for ln in norm[:len(imps)] if not re.match(r"^\s*import\s", ln))
        norm = imps + rest
        if not norm or not norm[0].startswith("import "):
            C["inelig:header_not_import_first"] += 1; f.write(json.dumps(rec) + "\n"); continue
        text = "\n".join(norm) + "\n" + head + "\n  sorry\n"
        rec.update(eligible=True, text=text); C["shape_ok"] += 1
        f.write(json.dumps(rec) + "\n")
for k_, v in sorted(C.items()): print(k_, v)
