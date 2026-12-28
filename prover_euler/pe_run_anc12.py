"""Run a bundle anc12 script (scan.py / prep.py) on Euler without editing the file on disk.

Only two kinds of change, both outside the computation:
  * the host path literals for the anc12 work dir and the repo are substituted (printed as a count);
  * `track_d2.cpu_budget` is provided as a shim with `require` (same semantics) and a no-op `reserve`
    context manager: Zahedi's host CPU ledger does not exist on Euler (Slurm accounts the job).
Usage: pe_run_anc12.py BUNDLE REPO WORKDIR SCRIPT.py [args...]
"""
import contextlib, os, sys, types
bundle, repo, work, script = sys.argv[1:5]
src_path = os.path.join(bundle, "code/anc12", script)
src = open(src_path).read()
subs = {"/tmp/spongn/lvr-screen-private/work/anc12": work, "/tmp/spongn/learned-variable-recurrence": repo}
n = {k: src.count(k) for k in subs}
for k, v in subs.items():
    src = src.replace(k, v)
print("path substitutions", {os.path.basename(k): c for k, c in n.items()}, "remaining /tmp/spongn:", src.count("/tmp/spongn"), flush=True)
sys.path.insert(0, repo); sys.path.insert(0, os.path.join(bundle, "code/anc12"))
import track_d2  # real package (namespace) from the exported repo
shim = types.ModuleType("track_d2.cpu_budget")
def require(ok):
    if not ok:
        raise ValueError("CPU budget or accounting integrity")
@contextlib.contextmanager
def reserve(name, bound_s, cores):
    yield None
shim.require, shim.reserve = require, reserve
sys.modules["track_d2.cpu_budget"] = shim
sys.argv = [src_path] + sys.argv[5:]
exec(compile(src, src_path, "exec"), {"__name__": "__main__", "__file__": src_path})
