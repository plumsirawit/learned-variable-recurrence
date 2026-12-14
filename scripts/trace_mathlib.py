#!/usr/bin/env python3
"""LVR-Prover v1, M4 data: trace Mathlib files with the Lean REPL (file mode, allTactics) into
(goal-before, tactic) records, a lightweight LeanDojo-style tracer.

For each file: one REPL process elaborates it (imports only that file's dependencies) and returns every tactic
invocation with its pretty-printed goals-before, position and the constants it used. Records are written to
/tmp/lvr-spongn/traces/<path with / -> __>.json.gz together with the enclosing declaration name (found by
scanning the source backwards for theorem/lemma/example/instance/def) and whether the tactic is the first one
of its declaration (the theorem's initial goal).
Usage: trace_mathlib.py <dir-or-file> [...] [--procs 32] [--timeout 900]"""
import argparse
import gzip
import json
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.lean_repl import ENV, LEAN  # noqa: E402

MATHLIB = Path(f"{LEAN}/prover/.lake/packages/mathlib")
OUT = Path("/tmp/lvr-spongn/traces")
DECL = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable|nonrec)\s+)*"
                  r"(theorem|lemma|example|instance|def|abbrev)\b\s*([^\s:({\[]*)")


def decl_index(lines):
    """For each line number (1-based), the (kind, name, start_line) of the declaration it belongs to."""
    cur, out = (None, None, 0), [None]
    for i, ln in enumerate(lines, 1):
        m = DECL.match(ln)
        if m:
            cur = (m.group(1), m.group(2) or "_", i)
        out.append(cur)
    return out


def trace(args):
    rel, timeout = args
    src = MATHLIB / rel
    of = OUT / (rel.replace("/", "__") + ".json.gz")
    if of.exists():
        return rel, "cached", 0
    t0 = time.time()
    try:
        p = subprocess.run(["nice", "-n", "15", "lake", "env", f"{LEAN}/repl/.lake/build/bin/repl"],
                           input=json.dumps({"path": str(src), "allTactics": True}) + "\n\n",
                           capture_output=True, text=True, cwd=f"{LEAN}/prover", env=ENV, timeout=timeout)
        d = json.loads(p.stdout.strip().split("\n\n")[0])
    except subprocess.TimeoutExpired:
        return rel, "timeout", time.time() - t0
    except Exception as e:
        return rel, f"error {type(e).__name__}", time.time() - t0
    lines = src.read_text().splitlines()
    di = decl_index(lines)
    recs, seen = [], set()
    for t in d.get("tactics", []):
        ln = t["pos"]["line"]
        kind, name, start = di[ln] if ln < len(di) else (None, None, 0)
        key = (kind, name, start)
        recs.append({"file": rel, "decl_kind": kind, "decl": name, "decl_line": start, "line": ln,
                     "col": t["pos"]["column"], "tactic": t["tactic"], "goals": t["goals"],
                     "used": t.get("usedConstants", []), "first": key not in seen})
        seen.add(key)
    errs = [m for m in d.get("messages", []) if m.get("severity") == "error"]
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = of.with_suffix(".tmp")
    with gzip.open(tmp, "wt") as f:
        json.dump({"file": rel, "n_lines": len(lines), "errors": len(errs), "tactics": recs}, f)
    tmp.rename(of)
    return rel, f"ok {len(recs)} tactics, {len(errs)} errors", time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--procs", type=int, default=32)
    ap.add_argument("--timeout", type=float, default=900)
    a = ap.parse_args()
    files = []
    for p in a.paths:
        q = MATHLIB / p
        files += sorted(str(f.relative_to(MATHLIB)) for f in ([q] if q.is_file() else q.rglob("*.lean")))
    print(f"{len(files)} files", flush=True)
    t0 = time.time(); n = 0
    with mp.Pool(a.procs) as pool:
        for rel, status, secs in pool.imap_unordered(trace, [(f, a.timeout) for f in files]):
            n += 1
            print(f"[{n}/{len(files)} {time.time() - t0:.0f}s] {rel}: {status} ({secs:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
