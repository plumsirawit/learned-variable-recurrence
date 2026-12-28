"""Aggregate probe of the C1 pool files at the pinned Mathlib: header style and target-declaration shape."""
import json, re, sys, collections
mathlib, pool = sys.argv[1:3]
rows = [json.loads(l) for l in open(pool)]
C = collections.Counter()
for r in rows:
    lines = open(f"{mathlib}/{r['file']}", encoding="utf-8").read().split("\n")
    first = next((l for l in lines if l.strip() and not l.startswith(("/-", "--", " ", "Copyright", "Released", "Authors"))), "")
    C["header:" + first.split()[0] if first else "header:none"] += 1
    C["public_import" if any(l.startswith("public import") for l in lines) else "plain_import"] += 1
    L = lines[r["decl_line"] - 1] if r["decl_line"] - 1 < len(lines) else ""
    kw = re.match(r"^\s*((?:@\[[^\]]*\]\s*)?(?:(?:private|protected|nonrec|noncomputable)\s+)*)(theorem|lemma|def|abbrev|instance)\b", L)
    C["declline:" + ("none" if not kw else ("mod+" if kw.group(1).strip() else "") + kw.group(2))] += 1
    C["role:" + r["role"]] += 1
for k, v in sorted(C.items()): print(k, v)
