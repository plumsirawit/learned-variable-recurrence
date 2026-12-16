#!/usr/bin/env python3
"""Premise labels for Mathlib tactic records.

An identifier in the tactic text is resolved against the exported Mathlib constants
(/tmp/lvr-spongn/premises/premises.jsonl, from scripts/export_premises.lean):
- an exact full-name match wins;
- otherwise a unique suffix match ('.'+ident), preferring names whose namespace prefix occurs in the goal;
- otherwise the identifier is unresolved, e.g. a local hypothesis.

Theorems only. Definitions are reported separately as `defs`, for unfold/simp.
Writes {split}_premises.jsonl.gz with the record index and its labels, plus label_stats.json."""
import gzip
import sys
import json
import re
import collections
from pathlib import Path

P = Path("/tmp/lvr-spongn/premises")
DS = Path("/tmp/lvr-spongn/mathlib_ds")
IDENT = re.compile(r"(?<![\w.'])([A-Za-z_][\w']*(?:\.[A-Za-z_][\w']*)*)")
KEYWORDS = {"at", "with", "only", "using", "fun", "by", "in", "this", "if", "then", "else", "do", "let", "have", "show",
            "from", "rfl", "_", "generalizing", "says"}


V2 = len(sys.argv) > 1 and sys.argv[1] == "v2"   # v2: all libraries (Init/Std/Batteries/Mathlib) + accessibility
CORPUS = "premises_all.jsonl" if V2 else "premises.jsonl"
ACC = None


def load():
    full, suff = {}, collections.defaultdict(list)
    for l in open(P / CORPUS):
        d = json.loads(l)
        full[d["name"]] = d
        parts = d["name"].split(".")
        for i in range(1, len(parts)):
            suff[".".join(parts[i:])].append(d["name"])
    return full, suff


def resolve(ident, goal, full, suff, file=None):
    if ident in full:
        return [ident]
    c = suff.get(ident, [])
    if ACC is not None and file and len(c) > 1:           # v2: keep only candidates importable from the file
        acc = [n for n in c if ACC.accessible(file, n)]
        c = acc if acc else c
    if len(c) <= 1:
        return c
    pref = [n for n in c if n.rsplit(".", len(ident.split(".")))[0].split(".")[-1] in goal]
    return pref[:3] if pref else c[:3] if len(c) <= 3 else []


TACTICS = None


def local_names(goal):
    """Names bound in the goal's local context (`x y hx : T` lines)."""
    out = set()
    for line in goal.split("\n"):
        if " : " in line and not line.startswith("⊢"):
            out.update(line.split(" : ")[0].split())
    return out


def labels(tactic, goal, full, suff, file=None):
    global TACTICS
    if TACTICS is None:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import mathlib_dataset as MD
        TACTICS = set(MD.ATOMIC) | set(MD.AUTO) | {"at", "ext", "rw", "conv", "calc", "show", "unfold", "change",
                                                   "congr", "gcongr", "field_simp", "push_cast", "norm_cast", "convert"}
    thms, defs = set(), set()
    loc = local_names(goal)
    binders = set(re.findall(r"(?:fun|intro|rintro|obtain|with|⟨)\s*([\w']+)", tactic))
    for m in IDENT.finditer(tactic):
        tok = m.group(1)
        root = tok.split(".")[0]
        if tok in KEYWORDS or tok in TACTICS or root in loc or root in binders:
            continue
        if tok not in full and re.fullmatch(r"h[\w']{0,5}", tok):   # hypothesis-like names introduced by the tactic
            continue
        for n in resolve(tok, goal, full, suff, file):
            (thms if full[n]["kind"] == "thm" else defs).add(n)
    return sorted(thms), sorted(defs)


def main():
    global ACC
    full, suff = load()
    if V2:
        import accessible
        ACC = accessible.Access(CORPUS)
    sfx = "2" if V2 else ""
    stats = {"n_constants": len(full), "n_thm": sum(d["kind"] == "thm" for d in full.values())}
    for split in ("train", "dev", "test"):
        cnt = collections.Counter(); n = 0
        with gzip.open(DS / f"{split}_premises{sfx}.jsonl.gz", "wt") as out:
            for i, l in enumerate(gzip.open(DS / f"{split}.jsonl.gz", "rt")):
                r = json.loads(l)
                t, d = labels(r["tactic"], r["goal"], full, suff, r["file"])
                out.write(json.dumps({"i": i, "thms": t, "defs": d}) + "\n")
                n += 1; cnt["with_thm"] += bool(t); cnt["n_thm_labels"] += len(t)
                cnt[f"with_thm_{r['cls']}"] += bool(t); cnt[f"n_{r['cls']}"] += 1
        stats[split] = dict(cnt, records=n)
    (DS / f"premise_label_stats{sfx}.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
