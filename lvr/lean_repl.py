"""Python bridge to the leanprover-community Lean REPL (LVR-Prover v1, milestone M0).

One `Repl` = one REPL process with Mathlib imported once (env 0). Requests are JSON objects separated by
a blank line; responses are JSON objects (possibly multi-line) followed by a blank line.
  r = Repl(); st = r.start_goal("theorem x (a b : Nat) : a + b = b + a")  -> (proofState, [goals])
  r.tactic(st, "rw [Nat.add_comm]") -> {"proofState": k, "goals": [...], "proofStatus": ...} or {"error": ...}
Each call has a timeout; on timeout the process is killed and restarted (the caller sees {"error": "timeout"}).
Environment: see reports/environment.md (Lean toolchain and Mathlib live in /tmp/lvr-spongn)."""
import json
import os
import select
import signal
import subprocess
import time

LEAN = "/tmp/lvr-spongn/lean"
ENV = dict(os.environ, ELAN_HOME="/tmp/lvr-spongn/elan", XDG_CACHE_HOME="/tmp/lvr-spongn/cache",
           MATHLIB_CACHE_DIR="/tmp/lvr-spongn/cache/mathlib",
           PATH="/tmp/lvr-spongn/elan/bin:" + os.environ.get("PATH", ""))


class Repl:
    def __init__(self, imports="import Mathlib", timeout=30.0, nice=0, max_calls=20000):
        # The REPL keeps every environment and proof state it creates (RSS grew to ~27 GB after ~3 h of expert
        # iteration, 15 Dec 01:57), so it is restarted after max_calls requests, only between proofs (start_goal).
        self.imports, self.timeout, self.nice, self.max_calls = imports, timeout, nice, max_calls
        self.calls = 0
        self.p = None
        self.n_restarts = -1
        self._start()

    def _start(self):
        if self.p is not None:
            self.close()
        self.p = subprocess.Popen(["nice", "-n", str(self.nice), "lake", "env", f"{LEAN}/repl/.lake/build/bin/repl"],
                                  cwd=f"{LEAN}/prover", env=ENV, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, bufsize=0,
                                  start_new_session=True)       # own process group: close() kills lake AND repl
        self.buf = b""
        self.calls = 0
        self.n_restarts += 1
        r = self._send({"cmd": self.imports}, timeout=300)
        if "env" not in r:
            raise RuntimeError(f"REPL failed to import: {r}")
        self.env0 = r["env"]

    def _send(self, obj, timeout=None):
        timeout = timeout or self.timeout
        self.calls += 1
        self.p.stdin.write((json.dumps(obj) + "\n\n").encode())
        self.p.stdin.flush()
        deadline = time.time() + timeout
        while b"\n\n" not in self.buf:
            left = deadline - time.time()
            if left <= 0:
                self._start()
                return {"error": "timeout"}
            rd, _, _ = select.select([self.p.stdout], [], [], left)
            if rd:
                chunk = os.read(self.p.stdout.fileno(), 1 << 16)
                if not chunk:
                    self._start()
                    return {"error": "repl exited"}
                self.buf += chunk
        msg, self.buf = self.buf.split(b"\n\n", 1)
        return json.loads(msg)

    def command(self, code, env=None):
        return self._send({"cmd": code, "env": self.env0 if env is None else env})

    def start_goal(self, statement):
        """statement: a `theorem`/`example` header without proof. Returns (proofState, goals) or (None, error)."""
        if self.max_calls and self.calls > self.max_calls:
            self._start()
        r = self.command(statement + " := by sorry")
        if "sorries" not in r or not r["sorries"]:
            return None, r
        errs = [m for m in r.get("messages", []) if m.get("severity") == "error"]
        if errs:
            return None, errs
        s = r["sorries"][0]
        return s["proofState"], [s["goal"]]

    def tactic(self, proof_state, tac):
        r = self._send({"tactic": tac, "proofState": proof_state})
        if "message" in r and "proofState" not in r:            # REPL-level error (e.g. tactic failed to parse/run)
            return {"error": r["message"]}
        errs = [m for m in r.get("messages", []) if m.get("severity") == "error"]
        if errs:
            return {"error": errs[0].get("data", "")}
        return r

    def close(self):
        try:
            os.killpg(self.p.pid, signal.SIGKILL)               # killing only `lake` orphaned the repl child
        except Exception:
            pass
        try:
            self.p.wait(5)
        except Exception:
            pass


if __name__ == "__main__":
    t0 = time.time(); r = Repl(); print(f"started in {time.time() - t0:.1f}s")
    ps, g = r.start_goal("example (G : Type) [CommGroup G] (a b c : G) : a * b * c = c * (b * a)")
    print(ps, g)
    print(r.tactic(ps, "rw [mul_comm c]"))
    print(r.tactic(ps, "rw [foo_bar]"))
    print(r.tactic(ps, "simp [mul_comm, mul_left_comm, mul_assoc]"))
