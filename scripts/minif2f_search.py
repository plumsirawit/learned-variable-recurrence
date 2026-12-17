#!/usr/bin/env python3
"""miniF2F (Lean 4, yangky11/miniF2F-lean4) evaluation with the M4 search harness.

Statements come from /tmp/lvr-spongn/minif2f_src/miniF2F-lean4/MiniF2F/{Test,Valid}/*.lean. They are written for
Lean v4.24, and we run Lean 4.37-rc2 with a newer Mathlib, so each statement is first elaborated. Statements that
fail are reported as version drift and excluded.

Search: best-first, the same as scripts/m4_search.py (policy, or the one-shot automation portfolio when
policy=None). Verification: the problem file with `sorry` replaced by the found tactics is compiled with
`lake env lean`; any error or `sorry` rejects the proof.

Usage: minif2f_search.py '{"name": "...", "split": "Test", "policy": "...", "track": "auto", "k": 8, ...}'
Output: /tmp/lvr-spongn/runs_m4/minif2f_<name>/results_<shard>.jsonl"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
from lvr.lean_repl import ENV, LEAN, Repl  # noqa: E402
import m4_search as S  # noqa: E402

SPEC = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("{") else {}
SRC = Path("/tmp/lvr-spongn/minif2f_src/miniF2F-lean4/MiniF2F")


def parse(path):
    txt = path.read_text()
    opens = "\n".join(l for l in txt.splitlines() if l.startswith("open "))
    m = re.search(r"(theorem\s.*?):=\s*by\s+sorry", txt, re.S)
    return txt, opens, m.group(1).strip() if m else None


def verify(txt, tactics):
    body = "\n  ".join(t.replace("\n", "\n  ") for t in tactics)
    new = re.sub(r":=\s*by\s+sorry", ":= by\n  " + body.replace("\\", "\\\\"), txt, count=1)
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp/lvr-spongn", delete=False) as f:
        f.write(new); fn = f.name
    p = subprocess.run(["lake", "env", "lean", fn], capture_output=True, text=True, cwd=f"{LEAN}/prover", env=ENV,
                       timeout=1800)
    Path(fn).unlink()
    out = p.stdout + p.stderr
    bad = p.returncode != 0 or re.search(r": error", out) or "sorry" in out
    return not bad, out[:1500]


def main():
    sp = SPEC
    files = sorted((SRC / sp.get("split", "Test")).glob("*.lean"))
    files = files[sp.get("shard", 0)::sp.get("nshards", 1)]
    out = Path(f"/tmp/lvr-spongn/runs_m4/minif2f_{sp['name']}"); out.mkdir(parents=True, exist_ok=True)
    rpath = out / f"results_{sp.get('shard', 0)}.jsonl"
    done = {json.loads(l)["name"] for l in open(rpath)} if rpath.exists() else set()
    res = open(rpath, "a")
    pol = None
    if sp.get("hf_policy"):                      # track B: open checkpoint via vLLM (venv_vllm)
        pol = S.VLLMPolicy(sp["hf_policy"], sp.get("sep", ":::"), sp.get("gpu_mem", 0.35))
    elif sp.get("policy"):
        rspec = json.loads((Path(sp["policy"]) / "result.json").read_text())["spec"]
        pol = (S.PtrPolicy if rspec.get("ptr") else S.Policy)(sp["policy"], sp.get("device", "cuda"))
    R = Repl(timeout=sp.get("tac_timeout", 10))
    for f in files:
        if f.stem in done:
            continue
        txt, opens, stmt = parse(f)
        rec = {"name": f.stem}
        if stmt is None:
            rec["status"] = "parse_fail"
        else:
            try:
                ps, g = R.start_goal(opens + "\n\n" + stmt)
            except Exception as e:                      # REPL crash or timeout: restart and record
                ps, g = None, str(e)[:300]; R._start()
            if ps is None:
                rec.update(status="elab_fail", err=str(g)[:300])
            else:
                if pol is not None:
                    pol.ctx = (None, None)
                proof, exp, secs = S.search(R, ps, g[0], pol, sp)
                rec.update(status="ok", solved=proof is not None, proof=proof, exp=exp, s=round(secs, 1))
                if proof is not None:
                    ok, log = verify(txt, proof)
                    rec["verified"] = ok
                    if not ok:
                        rec["verify_log"] = log[:400]
        res.write(json.dumps(rec) + "\n"); res.flush()
        print(rec["name"], rec["status"], rec.get("verified"), flush=True)
    R.close()


if __name__ == "__main__":
    main()
