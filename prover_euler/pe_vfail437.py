"""Diagnose cold-verification failures of the 4.37 re-baseline (Dante, after check-in 61). CPU only; aggregates only.

For every search that closed in the driver session (status C) but failed the bundle's cold verifier:
  cold   - the bundle's own verification text (search._verify's construction, 4.37 shim), compiled again with the Lean
           messages captured: first-error category, and whether it reproduces;
  module - the same proof spliced into the MODULE build of the target (dev panel only): does the plain-file
           conversion cause the failure;
  replay - the found tactics replayed in a fresh driver session (4.37 port): is the close reproducible, and does any
           tactic come back E/P/O differently (session-side nondeterminism);
  driver - the cold file with the driver body inserted after the imports, as in the session, and the proof spliced
           in: does session-only context (bundle check-in 603's name-resolution gap) explain it.
  python3 -I pe_vfail437.py BUNDLE ENV_REPO TC BODY437 RESULTS_DIR PLAIN.jsonl MODULE.jsonl VALID.jsonl WORKDIR JOBS
"""
import collections, concurrent.futures as cf, glob, json, os, re, subprocess, sys

bundle, env_repo, tc, body437, R, tpl, tmod, tval, wd, jobs = sys.argv[1:11]
sys.path.insert(0, os.path.join(bundle, "code/evaldev")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mktemp, search  # noqa: E402
from driver_py import Driver  # noqa: E402
import pe_lean437  # noqa: E402
mktemp.BODY = open(body437).read(); pe_lean437.apply(search, mktemp)
os.makedirs(wd, exist_ok=True)
env = dict(os.environ, PATH=tc + ":" + os.environ["PATH"])
TP = {r["rel"]: r for r in map(json.loads, open(tpl))}
TM = {r["rel"]: r for r in map(json.loads, open(tmod))}
TV = {r["rel"]: r for r in map(json.loads, open(tval))}

cases, controls = [], []
STRICT = os.environ.get("BODY_STRICT")
DUMP = os.environ.get("VF_DUMP")  # private per-item dump (scratch, 600); never in git
PFX = os.environ.get("VF_PREFIX", "rb437")
for d in sorted(glob.glob(os.path.join(R, PFX + "_*"))):
    panel = "dev" if f"/{PFX}_dev_" in d else ("valid" if f"/{PFX}_valid_" in d else None)
    if panel is None: continue
    lab = os.path.basename(d).split("_", 2)[2]
    for p in glob.glob(os.path.join(d, "shard*.jsonl")):
        for l in open(p):
            r = json.loads(l)
            if r.get("solved_at") is not None and not r.get("verified") and r.get("found"):
                cases.append((panel, lab, r["rel"], r["decl"], r["found"]["tactics"]))
            elif r.get("verified") and r.get("found") and len(controls) < 400:
                controls.append((panel, lab, r["rel"], r["decl"], r["found"]["tactics"]))


def cat(out):
    errs = [l for l in out.splitlines() if re.search(r":\d+:\d+: error", l)]
    if not errs: return "no_error"
    e = re.sub(r"^.*?: error(\([\w.]+\))?: ", "", errs[0])
    for k, rx in (("unknown_identifier", r"[Uu]nknown (identifier|constant)"), ("type_mismatch", r"[Tt]ype mismatch"),
                  ("unsolved_goals", r"unsolved goals"), ("no_goals", r"no goals"), ("timeout_heartbeats", r"heartbeats|timeout"),
                  ("parse", r"unexpected|expected"), ("failed_synth", r"synthesize"), ("simp_fail", r"simp"),
                  ("rewrite_fail", r"rewrite|motive"), ("linarith_omega", r"linarith|omega"), ("ambiguous", r"[Aa]mbiguous"),
                  ("other", r".")):
        if re.search(rx, e): return k
    return "other"


def vtext(target_text, tactics, with_body=False):
    """search._verify's file construction, optionally with the driver body inserted after the imports."""
    text = mktemp.strip_comments(target_text)
    last = list(mktemp._DECL.finditer(text))[-1]
    span = text[last.start():]; m = list(mktemp._SORRY.finditer(span))[0]
    before = span[:m.start()].rstrip()
    ind = "\n".join("  " + ln for t in tactics for ln in t.split("\n"))
    block = ("\n" + ind) if re.search(r"\bby$", before) else ("by\n" + ind)
    v = text[:last.start()] + span[:m.start()] + block + span[m.end():]
    L = v.splitlines(keepends=True); i = 0
    while i < len(L) and search._IMPORT.match(L[i]): i += 1
    head = "".join(L[:i]) or "import Lean\n"
    body = ("\n" + mktemp.BODY.replace("__CMD_FIFO_PATH__", "/nonexistent").replace("__RESP_FIFO_PATH__", "/nonexistent")
            + "\n") if with_body else ""
    return head + body + "".join(L[i:])


def compile_(txt, tag):
    p = os.path.join(wd, tag + ".lean"); open(p, "w").write(txt)
    try:
        r = subprocess.run(["lake", "env", "lean", p], cwd=env_repo, env=env, capture_output=True, text=True, timeout=300)
        out = (r.stdout + r.stderr).replace("declaration uses `sorry`", "declaration uses 'sorry'")
        ok = r.returncode == 0 and ": error" not in out and "declaration uses 'sorry'" not in out
    except subprocess.TimeoutExpired:
        out, ok = "", False
    finally:
        try: os.remove(p)
        except OSError: pass
    return ok, out


def replay(target_text, tactics, tag):
    cf_, rf, tf = (os.path.join(wd, f"{x}_{tag}{e}") for x, e in (("cmd", ".fifo"), ("resp", ".fifo"), ("t", ".lean")))
    mktemp.write_temp(tf, target_text, cf_, rf)
    d = Driver(env_repo, tc, tf, cf_, rf, tac_timeout=10.0)
    d.start(); g = d.initial(timeout=150.0); st = None
    if g is not None:
        for t in tactics:
            st, _ = d.tactic(t)
            if st != "O": break
    d.end(); d.close()
    for f in (cf_, rf, tf):
        try: os.remove(f)
        except OSError: pass
    return st


def one(ic):
    i, (panel, lab, rel, decl, tacs) = ic
    T = (TP if panel == "dev" else TV)[rel]["text"]
    ok_c, out_c = compile_(vtext(T, tacs), f"c{i}")
    res = {"panel": panel, "arch": "R-LN-21M" if "rln" in lab else "D8-42M", "cold_ok": ok_c, "cold_cat": cat(out_c)}
    if panel == "dev" and rel in TM:
        ok_m, out_m = compile_(vtext(TM[rel]["text"], tacs), f"m{i}"); res.update(module_ok=ok_m, module_cat=cat(out_m))
    ok_d, out_d = compile_(vtext(T, tacs, with_body=True), f"d{i}"); res.update(driver_ok=ok_d, driver_cat=cat(out_d))
    res["replay_status"] = replay(T, tacs, f"r{i}")
    res["first_err"] = next((l for l in out_c.splitlines() if ": error" in l), "")[:300]
    res["n_tactics"] = len(tacs); res["multiline"] = any("\n" in t for t in tacs)
    return res


def strict_one(ic):
    i, (panel, lab, rel, decl, tacs) = ic
    T = (TP if panel == "dev" else TV)[rel]["text"]
    return replay(T, tacs, f"s{i}")


def ctl_one(ic):
    i, (panel, lab, rel, decl, tacs) = ic
    T = (TP if panel == "dev" else TV)[rel]["text"]
    return compile_(vtext(T, tacs), f"k{i}")[0], compile_(vtext(T, tacs, with_body=True), f"q{i}")[0]


ctl = controls[::max(1, len(controls) // 60)][:60]
with cf.ThreadPoolExecutor(int(jobs)) as ex:
    out = list(ex.map(one, enumerate(cases)))
    ctl_res = list(ex.map(ctl_one, enumerate(ctl)))
if STRICT:
    mktemp.BODY = open(STRICT).read()
    with cf.ThreadPoolExecutor(int(jobs)) as ex:
        st = list(ex.map(strict_one, enumerate(cases)))
        st_ctl = list(ex.map(strict_one, [(i + 100000, c) for i, c in enumerate(ctl)]))
    for r, s_ in zip(out, st): r["strict_status"] = s_
A = collections.defaultdict(collections.Counter)
for r in out:
    k = f'{r["panel"]}|{r["arch"]}'
    A[k]["cases"] += 1; A[k]["cold_still_fails"] += not r["cold_ok"]; A[k]["cold_cat:" + r["cold_cat"]] += 1
    A[k]["driver_ctx_passes"] += r["driver_ok"]; A[k]["replay:" + str(r["replay_status"])] += 1
    A[k]["multiline"] += r["multiline"]
    if "module_ok" in r: A[k]["module_passes"] += r["module_ok"]
    if "strict_status" in r: A[k]["strict:" + str(r["strict_status"])] += 1
C = collections.Counter(n=len(ctl), cold_ok=sum(a for a, _ in ctl_res), driver_ctx_ok=sum(b for _, b in ctl_res))
if STRICT: C.update("strict:" + str(x) for x in st_ctl)
print("VFAIL", json.dumps({k: dict(sorted(v.items())) for k, v in sorted(A.items())}, indent=1))
print("VCTRL", json.dumps(dict(sorted(C.items()))))
if DUMP:
    fd = os.open(DUMP, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        for (panel, lab, rel, decl, tacs), r in zip(cases, out):
            f.write(json.dumps(dict(r, label=lab, rel=rel, tactics=tacs)) + "\n")
