"""Reproduce logging and process-lifetime hazards without changing or importing the GPU stack.

Run from repo root on the handoff revision. No Mathlib records or Lean installation required.
"""
import ast
import gzip
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace


def load_function(path, name, **bindings):
    tree = ast.parse(Path(path).read_text())
    func = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[func], type_ignores=[]), path, "exec"), bindings)
    return bindings[name]


def main():
    # Historical negative control, including after upstream repaired the harness.
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for name in ("m4_search", "fail_extract"):
            (base / f"{name}.py").write_bytes(subprocess.check_output(
                ["git", "show", f"8053b2cf97695e048f50180c680d528bfb106d99daf4c9d4789cd93aac5cae26:scripts/{name}.py"]))
        reproduce(base)


def reproduce(base):
    stats = {}
    search = load_function(str(base / "m4_search.py"), "search", STATS=stats, time=time)
    policy = SimpleNamespace(sample=lambda *_: [("slow", -1.), ("close", -2.)])
    spec = {"track": "auto", "log_fail": True}

    class Process:
        n_restarts = 0
        stale = 0

        def tactic(self, ps, tac):
            if self.n_restarts:
                self.stale += 1
                return {"error": "unknown proof state"}
            if tac == "slow":
                self.n_restarts += 1  # Repl._send calls _start on wall timeout
                return {"error": "timeout"}
            return {"proofStatus": "Completed"}

    repl = Process()
    for ps in (41, 42):  # file_states prepared both IDs in the old process
        proof, _, _ = search(repl, ps, "goal", policy, spec, {})
        assert proof is None
    print("Forced restart, stale calls on current and following theorem:", repl.stale)
    assert repl.stale == 3

    def tactic(ps, tac):
        return {"goals": ["goal"], "proofState": 45} if tac == "slow" else {"proofStatus": "Completed"}

    tree = {"file": "toy", "decl": "example", "decl_line": 1}
    proof, _, _ = search(SimpleNamespace(tactic=tactic), 41, "goal", policy, spec, tree)
    assert proof == ["close"] and stats["dup"] == 1 and tree["closer"]["tac"] == "close"
    with tempfile.TemporaryDirectory() as d:
        inp, out = Path(d) / "tree.gz", Path(d) / "attempts.gz"
        with gzip.open(inp, "wt") as f:
            f.write(json.dumps(tree) + "\n")
        subprocess.run([sys.executable, str(base / "fail_extract.py"), out, inp], check=True)
        with gzip.open(out, "rt") as f:
            rows = list(f)
        print("Actual calls, extracted rows:", stats["run"], len(rows))
        assert stats["run"] == 2 and not rows


if __name__ == "__main__":
    main()
