#!/usr/bin/env python3
"""Independent re-verification of claimed proofs: writes them into fresh .lean files (one `example` per proof,
`import Mathlib`), compiles each file with `lake env lean` (no REPL, no search state), and maps every error
message back to its proof by line range. A proof counts as verified only if its block has no error and the file
emits no `sorry` warning for it.
Input: one or more proofs.jsonl files (records with "statement" = `example ... : P` and "tactics" = [str]).
Output: <proofs dir>/verify.json with per-file counts; prints a summary.
Usage: verify_proofs.py runs/x/proofs.jsonl [...] [--chunk 200] [--procs 16]"""
import argparse
import json
import multiprocessing as mp
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.lean_repl import ENV, LEAN  # noqa: E402

POS = re.compile(r"^[^:\n]*\.lean:(\d+):(\d+): (error|warning)", re.M)


def check_chunk(proofs):
    lines, spans = ["import Mathlib", ""], []
    for pr in proofs:
        st = pr["statement"].strip()
        assert st.startswith("example") and "sorry" not in st
        start = len(lines) + 1
        lines.append(st + " := by")
        lines += ["  " + t for t in pr["tactics"]]
        lines.append("")
        spans.append((start, len(lines)))
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp/lvr-spongn", delete=False) as f:
        f.write("\n".join(lines)); fn = f.name
    p = subprocess.run(["lake", "env", "lean", fn], capture_output=True, text=True,
                       cwd=f"{LEAN}/prover", env=ENV, timeout=3600)
    Path(fn).unlink()
    out = p.stdout + p.stderr
    bad = set()
    for m in POS.finditer(out):
        ln, sev = int(m.group(1)), m.group(3)
        msg = out[m.end():m.end() + 200]
        if sev == "error" or "sorry" in msg:
            for i, (a, b) in enumerate(spans):
                if a <= ln <= b:
                    bad.add(i)
            if not any(a <= ln <= b for a, b in spans):
                bad.update(range(len(spans)))      # file-level error: reject the whole chunk
    if p.returncode != 0 and not bad:
        bad.update(range(len(spans)))
    return [i not in bad for i in range(len(proofs))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--chunk", type=int, default=200)
    ap.add_argument("--procs", type=int, default=16)
    a = ap.parse_args()
    for fpath in a.files:
        prs = [json.loads(l) for l in open(fpath) if l.strip()]
        chunks = [prs[i:i + a.chunk] for i in range(0, len(prs), a.chunk)]
        with mp.Pool(a.procs) as pool:
            oks = [x for r in pool.map(check_chunk, chunks) for x in r]
        cells = {}
        for pr, ok in zip(prs, oks):
            c = cells.setdefault(f"n{pr['n']}d{pr['d']}", {"claimed": 0, "verified": 0, "repl_ok": 0})
            c["claimed"] += 1; c["verified"] += ok; c["repl_ok"] += bool(pr.get("repl_ok"))
        res = {"file": fpath, "claimed": len(prs), "verified": sum(oks),
               "repl_ok": sum(bool(p.get("repl_ok")) for p in prs),
               "disagree_with_repl": sum(ok != bool(p["repl_ok"]) for p, ok in zip(prs, oks) if p.get("repl_ok") is not None),
               "cells": cells}
        (Path(fpath).parent / "verify.json").write_text(json.dumps(res, indent=1))
        print(json.dumps({k: v for k, v in res.items() if k != "cells"}), flush=True)


if __name__ == "__main__":
    main()
