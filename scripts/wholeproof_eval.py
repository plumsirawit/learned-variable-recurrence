#!/usr/bin/env python3
"""Track B: whole-proof pass@k evaluation of an open checkpoint (e.g. Goedel-Prover-V2-8B, Kimina-Prover-Distill)
on miniF2F in OUR toolchain (Lean 4.37-rc2), with E-reproduction labelling (reports/baselines/plan.md).

For each elaborating miniF2F statement: sample n completions with vLLM from a chat prompt; take the last ```lean
block; reject it unless it contains the original theorem statement verbatim (whitespace-normalised) and no
sorry/admit/native_decide/axiom declarations; check it in the REPL (env with Mathlib), then confirm every
REPL-accepted proof by compiling the full file with `lake env lean` (minif2f_search.verify).
Budget is recorded as generated tokens per problem. Runs in /tmp/lvr-spongn/venv_vllm.
Usage: wholeproof_eval.py '{"name": "goedel8b_p8", "model": "/tmp/lvr-spongn/models/Goedel-Prover-V2-8B",
                            "split": "Test", "n": 8, "max_tokens": 16384, "temp": 1.0, "prompt": "goedel"}'
Output: /tmp/lvr-spongn/runs_b/<name>/results.jsonl"""
import json
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
from lvr.lean_repl import Repl  # noqa: E402
import minif2f_search as MF  # noqa: E402

PROMPTS = {   # model-card prompt formats; {stmt} is the full miniF2F file text ending in `:= by sorry`
    "goedel": ("Complete the following Lean 4 code:\n\n```lean4\n{stmt}```\n\nBefore producing the Lean 4 code to "
               "formally prove the given theorem, provide a detailed proof plan outlining the main proof steps and "
               "strategies.\nThe plan should highlight key ideas, intermediate lemmas, and proof structures that "
               "will guide the construction of the final formal proof."),
    "kimina": "Think about and solve the following problem step by step in Lean 4.\n# Formal statement:\n```lean4\n{stmt}```\n",
}
BAD = re.compile(r"\b(sorry|admit|native_decide)\b|^\s*axiom\s", re.M)


def norm(s):
    return " ".join(s.split())


def extract(text):
    blocks = re.findall(r"```lean4?\s*\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else None


def main():
    sp = json.loads(sys.argv[1])
    from vllm import LLM, SamplingParams
    out = Path(f"/tmp/lvr-spongn/runs_b/{sp['name']}"); out.mkdir(parents=True, exist_ok=True)
    rpath = out / "results.jsonl"
    done = {json.loads(l)["name"] for l in open(rpath)} if rpath.exists() else set()
    files = sorted((MF.SRC / sp.get("split", "Test")).glob("*.lean"))
    files = files[sp.get("shard", 0)::sp.get("nshards", 1)]
    llm = LLM(model=sp["model"], gpu_memory_utilization=sp.get("gpu_mem", 0.85), max_model_len=sp.get("max_len", 20480))
    tok = llm.get_tokenizer()
    sparams = SamplingParams(n=sp.get("n", 8), temperature=sp.get("temp", 1.0), top_p=sp.get("top_p", 0.95),
                             max_tokens=sp.get("max_tokens", 16384))
    R = Repl(timeout=sp.get("check_timeout", 120))
    res = open(rpath, "a")
    todo = []
    for f in files:
        if f.stem in done:
            continue
        txt, opens, stmt = MF.parse(f)
        if stmt is None:
            res.write(json.dumps({"name": f.stem, "status": "parse_fail"}) + "\n"); continue
        ps, g = R.start_goal(opens + "\n\n" + stmt)               # same elaboration filter as minif2f_search
        if ps is None:
            res.write(json.dumps({"name": f.stem, "status": "elab_fail"}) + "\n"); continue
        todo.append((f, txt, opens, stmt))
    res.flush()
    B = sp.get("batch", 16)
    for i in range(0, len(todo), B):
        chunk = todo[i:i + B]
        prompts = []
        for f, txt, opens, stmt in chunk:
            body = txt.strip() + "\n"                 # Goedel card: the formal statement keeps `:= by sorry`
            msg = PROMPTS[sp.get("prompt", "goedel")].format(stmt=body)
            prompts.append(tok.apply_chat_template([{"role": "user", "content": msg}], tokenize=False,
                                                   add_generation_prompt=True))
        t0 = time.time()
        gens = llm.generate(prompts, sparams, use_tqdm=False)
        gen_s = time.time() - t0
        for (f, txt, opens, stmt), g in zip(chunk, gens):
            rec = {"name": f.stem, "status": "ok", "n": len(g.outputs), "gen_tokens": sum(len(o.token_ids) for o in g.outputs),
                   "gen_s_batch": round(gen_s, 1), "solved": False, "attempts": []}
            for k, o in enumerate(g.outputs):
                code = extract(o.text)
                a = {"k": k, "tokens": len(o.token_ids), "finish": o.finish_reason}
                if code is None:
                    a["why"] = "no_code"
                elif norm(stmt) not in norm(code):
                    a["why"] = "statement_changed"
                elif BAD.search(code):
                    a["why"] = "forbidden"
                else:
                    body = "\n".join(l for l in code.splitlines() if not l.startswith("import "))
                    r = R.command(body)
                    if "env" not in r:                                  # REPL-level failure or timeout
                        errs = [r]
                    else:
                        errs = [m for m in r.get("messages", []) if m.get("severity") == "error"
                                or "sorry" in m.get("data", "")]
                    if errs:
                        a["why"] = "lean_error"; a["msg"] = str(errs[0])[:300]
                    else:
                        imports = "\n".join(l for l in txt.splitlines() if l.startswith("import "))
                        ok, log = verify_file(imports + "\n" + body + "\n")
                        a["why"] = "verified" if ok else "file_check_failed"
                        if ok and not rec["solved"]:
                            rec["solved"] = True; rec["first_k"] = k; rec["proof"] = code[:4000]
                rec["attempts"].append(a)
                if rec["solved"] and sp.get("stop_on_first", True):
                    break
            res.write(json.dumps(rec) + "\n"); res.flush()
            print(rec["name"], rec["solved"], rec["gen_tokens"], flush=True)
    R.close()


def verify_file(src):
    import subprocess
    import tempfile
    from lvr.lean_repl import ENV, LEAN
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp/lvr-spongn", delete=False) as f:
        f.write(src); fn = f.name
    p = subprocess.run(["lake", "env", "lean", fn], capture_output=True, text=True, cwd=f"{LEAN}/prover", env=ENV,
                       timeout=1800)
    Path(fn).unlink()
    o = p.stdout + p.stderr
    return p.returncode == 0 and not re.search(r": error", o) and "sorry" not in o, o[:1500]


if __name__ == "__main__":
    main()
