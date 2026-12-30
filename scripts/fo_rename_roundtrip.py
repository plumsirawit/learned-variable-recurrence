#!/usr/bin/env python3
"""F2 spec §2 Lean round-trip check: does augment() (rename + shuffle, p = 1) keep rows elaborating?

For N dev rows (seed 13; goals without elided proofs / let-values; single-line tactics) build
  universe ... in
  example <binders from the hypotheses> : <target> := by
    <tactic>
    all_goals sorry
for the original row and for its augmented copy, and elaborate both in one Mathlib REPL env (restarted every 100
rows). Instances become [T]; inaccessible names are mapped to dgK identically in both versions (augment never renames
them). Criterion (spec): among rows whose ORIGINAL elaborates without error, >= 98% of augmented copies elaborate.
Aggregates to stdout; per-row records to /tmp/lvr-spongn/learnpilots/fo_roundtrip_items.jsonl (private).
Run under: systemd-run --user --scope -p MemoryMax=96G ... (OOM rule)."""
import gzip
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fo_augment as FA  # noqa: E402
from lvr.lean_repl import Repl  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 13      # 13 = development sample; 14 = fresh confirmation sample
OUT = Path(f"/tmp/lvr-spongn/learnpilots/fo_roundtrip_items_s{sys.argv[2] if len(sys.argv) > 2 else 13}.jsonl")
DAGN = re.compile(rf"{FA.IDC}*{FA.DAG}[\u2070-\u209F\u00B2\u00B3\u00B9]*")
OPEN = "open Finset Set Function Filter Topology BigOperators Real Nat in\n"
UNIV = re.compile(r"(?<![A-Za-z0-9_])(u|v|w|u_\d+|v_\d+|w_\d+|u\d|v\d|w\d)(?![A-Za-z0-9_'])")


def build(goal, tac):
    sp = FA._split(goal)
    if sp is None:
        return None
    _, entries, tail = sp
    dg = {}
    fix = lambda s: DAGN.sub(lambda m: dg.setdefault(m.group(0), f"dg{len(dg)}"), s)
    bnd = []
    for e in entries:
        txt = " ".join(x.strip() for x in e)
        names, typ = txt.split(" : ", 1)
        if all(FA.DAG in n for n in names.split()) and names.startswith("inst"):
            bnd.append(f"[{fix(typ)}]")
        else:
            bnd.append(f"({fix(names)} : {fix(typ)})")
    target = fix(" ".join(x.strip() for x in tail))[1:].strip()
    unis = sorted(set(UNIV.findall(goal)))
    pre = f"universe {' '.join(unis)} in\n" if unis else ""
    return OPEN + pre + f"example {' '.join(bnd)} : {target} := by\n  {fix(tac)}\n  all_goals sorry"


def ok(R, code):
    r = R.command(code)
    if "error" in r and "messages" not in r:
        return False, str(r.get("error"))[:200]
    errs = [m for m in r.get("messages", []) if m.get("severity") == "error"]
    return not errs, (errs[0].get("data", "")[:200] if errs else "")


def main():
    rows = [json.loads(l) for l in gzip.open("/tmp/lvr-spongn/mathlib_ds/dev.jsonl.gz", "rt")]
    rows = [r for r in rows if "\u22EF" not in r["goal"] and ":=" not in r["goal"] and "\n" not in r["tactic"]
            and FA._split(r["goal"]) is not None and len(r["goal"]) <= 1200]
    random.Random(SEED).shuffle(rows)
    R = None; res = []; fo = open(OUT, "w"); OUT.chmod(0o600)
    for i, r in enumerate(rows[:N]):
        if i % 100 == 0:
            if R is not None:
                R.close()
            R = Repl(timeout=30)
        g2, t2 = FA.augment(r["goal"], r["tactic"], random.Random(1000 + i), p=1.0)
        c0, c1 = build(r["goal"], r["tactic"]), build(g2, t2)
        if c0 is None or c1 is None:
            continue
        o0, e0 = ok(R, c0)
        o1, e1 = (ok(R, c1) if o0 else (None, ""))
        rec = {"i": i, "orig_ok": o0, "aug_ok": o1, "changed": (g2, t2) != (r["goal"], r["tactic"]), "err_aug": e1}
        res.append(rec); fo.write(json.dumps(dict(rec, code_orig=c0, code_aug=c1, err_orig=e0)) + "\n"); fo.flush()
        if (i + 1) % 25 == 0:
            n0 = sum(x["orig_ok"] for x in res); n1 = sum(bool(x["aug_ok"]) for x in res)
            print(f"{i + 1}: orig_ok {n0}/{len(res)} aug_ok {n1}/{n0}", flush=True)
    R.close()
    n0 = sum(x["orig_ok"] for x in res); n1 = sum(bool(x["aug_ok"]) for x in res)
    nch = sum(x["changed"] and x["orig_ok"] for x in res)
    rate = n1 / n0 if n0 else None
    print(json.dumps({"rows_tried": len(res), "orig_ok": n0, "aug_ok": n1, "aug_changed_among_ok": nch,
                      "keep_rate": rate, "criterion_0.98": None if rate is None else rate >= 0.98}))


if __name__ == "__main__":
    main()
