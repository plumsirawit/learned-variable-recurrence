"""Dev panel target check on 4.37 (env-train), before the re-baseline. For each sampled target, in the "module" and
"plain" builds:
  (1) raw elaboration of the target (proof `sorry`): ok, and wall seconds;
  (2) driver start through the bundle's mktemp/Driver with the 4.37 body and shim: are initial goals returned, and
      do they agree across modes;
  (3) cold-verifier sanity: TheoremSearch._verify with the tactic `sorry` must be REJECTED. Run without and with the
      4.37 shim, to show the quoting issue and its fix.
  python3 -I pe_devpanel_test.py BUNDLE ENV_REPO TC BODY437 MODULE.jsonl PLAIN.jsonl WORKDIR
Aggregates only (the panel is private).
"""
import collections, json, os, re, subprocess, sys, time

bundle, env_repo, tc, body437, tmod, tpl, wd = sys.argv[1:8]
sys.path.insert(0, os.path.join(bundle, "code/evaldev")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mktemp, search  # noqa: E402
from driver_py import Driver  # noqa: E402
import pe_lean437  # noqa: E402
os.makedirs(wd, exist_ok=True)
env = dict(os.environ, PATH=tc + ":" + os.environ["PATH"])
T = {"module": {r["rel"]: r for r in map(json.loads, open(tmod))}, "plain": {r["rel"]: r for r in map(json.loads, open(tpl))}}
rels = sorted(set(T["module"]) & set(T["plain"]))
TRACE_KIND = collections.Counter()
ERR = {"module": collections.Counter(), "plain": collections.Counter()}
C = collections.Counter(); secs = collections.defaultdict(list); goals = {}


def elab(text, tag):
    p = os.path.join(wd, f"raw_{tag}.lean"); open(p, "w").write(text)
    t0 = time.time()
    try:
        r = subprocess.run(["lake", "env", "lean", p], cwd=env_repo, env=env, capture_output=True, text=True, timeout=900)
        out = r.stdout + r.stderr
        ok = r.returncode == 0 and ": error" not in out and re.search(r"declaration uses ['`]sorry", out) is not None
    except subprocess.TimeoutExpired:
        ok = False
    return ok, time.time() - t0


def trace_goal(text, tag):
    """Goal text at the proof start, printed by `trace_state` (no driver): for the module vs plain comparison."""
    t2 = re.sub(r":= by\n  sorry\n$", ":= by\n  trace_state\n  sorry\n", text)
    p = os.path.join(wd, f"tr_{tag}.lean"); open(p, "w").write(t2)
    try:
        r = subprocess.run(["lake", "env", "lean", p], cwd=env_repo, env=env, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return None
    out = re.sub(r"(?m)^\S+\.lean:\d+:\d+: ", "@ ", r.stdout + r.stderr)   # positions differ between builds
    TRACE_KIND[out.split("\n", 1)[0][:30]] += 1
    return out.strip() if "⊢" in out else None


mktemp.BODY = open(body437).read()
for i, rel in enumerate(rels):
    tg = {m: trace_goal(T[m][rel]["text"], f"{m}{i}") for m in ("module", "plain")}
    if tg["module"] is not None and tg["plain"] is not None:
        C["trace_both"] += 1; C["trace_identical"] += tg["module"] == tg["plain"]
    for mode in ("module", "plain"):
        ok, s = elab(T[mode][rel]["text"], f"{mode}{i}")
        C[f"{mode}_elab_ok"] += ok; secs[mode].append(s)
        pe_lean437.apply(search, mktemp)
        cf, rf, tf = (os.path.join(wd, f"{x}_{mode}{i}{e}") for x, e in (("cmd", ".fifo"), ("resp", ".fifo"), ("t", ".lean")))
        try:
            mktemp.write_temp(tf, T[mode][rel]["text"], cf, rf)
        except ValueError as e:
            C[f"{mode}_mktemp_reject"] += 1; continue
        d = Driver(env_repo, tc, tf, cf, rf, tac_timeout=30.0, stderr_path=os.path.join(wd, f"err_{mode}{i}.log"))
        d.start(); g = d.initial(timeout=600.0); d.end(); d.close()
        C[f"{mode}_driver_goals"] += g is not None
        if g is None:                       # compile the temp file directly (FIFOs absent) to see Lean's errors
            try:
                r = subprocess.run(["lake", "env", "lean", tf], cwd=env_repo, env=env, capture_output=True, text=True,
                                   timeout=300)
                for ln in (r.stdout + r.stderr).splitlines():
                    if ": error" in ln:
                        ERR[mode][re.sub(r"^.*?:\d+:\d+: ", "", ln)[:120]] += 1
                        break
                else:
                    ERR[mode]["(no error line; rc=%d)" % r.returncode] += 1
            except subprocess.TimeoutExpired:
                ERR[mode]["(timeout)"] += 1
        goals[(mode, rel)] = "\n".join(g) if g is not None else None
    if goals.get(("module", rel)) is not None and goals.get(("plain", rel)) is not None:
        C["both_goals"] += 1; C["goals_identical"] += goals[("module", rel)] == goals[("plain", rel)]

# verifier sanity on the first target that elaborates, module build
import importlib
for rel in rels:
    txt = T["module"][rel]["text"]
    for shim in (False, True):
        importlib.reload(search); importlib.reload(mktemp); mktemp.BODY = open(body437).read()
        if shim:
            pe_lean437.apply(search, mktemp)
        else:
            mktemp._IMPORT = search._IMPORT = pe_lean437.IMPORT_437    # import block only, no quoting fix
        ts = search.TheoremSearch(None, env_repo, tc, wd, tag=f"v{int(shim)}")
        v = ts._verify(txt, ["sorry"], 0)
        C[f"verify_sorry_accepted_shim{int(shim)}"] += bool(v[0])
    break
q = lambda xs: [round(sorted(xs)[int(p * (len(xs) - 1))], 1) for p in (0.5, 0.9, 1.0)] if xs else []
print("TRACE_FIRSTLINE", json.dumps(TRACE_KIND.most_common(4), ensure_ascii=False))
for m in ERR:
    print("ERRSUM", m, json.dumps(ERR[m].most_common(8), ensure_ascii=False))
print("DPTEST", json.dumps({"n": len(rels), **dict(C), "elab_s_p50_p90_max": {m: q(v) for m, v in secs.items()}}))
