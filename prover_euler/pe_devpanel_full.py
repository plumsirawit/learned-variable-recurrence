"""Full dev panel (710) check on 4.37, before the re-baseline (Dante: plain-file conversion allowed only if the
module and plain builds give the same goals). For every key, elaborate both builds with `trace_state` at the proof
start and compare the whole Lean output, with file/position prefixes stripped. Aggregates only.
  python3 -I pe_devpanel_full.py MODULE.jsonl PLAIN.jsonl ENV_REPO TC WORKDIR JOBS
"""
import collections, concurrent.futures as cf, json, os, re, subprocess, sys

tmod, tpl, env_repo, tc, wd, jobs = sys.argv[1:7]
os.makedirs(wd, exist_ok=True)
env = dict(os.environ, PATH=tc + ":" + os.environ["PATH"])
M = {r["rel"]: r for r in map(json.loads, open(tmod))}
P = {r["rel"]: r for r in map(json.loads, open(tpl))}
rels = sorted(set(M) & set(P))


def trace(text, tag):
    t2 = re.sub(r":= by\n  sorry\n$", ':= by\n  trace "<<GOAL"\n  trace_state\n  trace "GOAL>>"\n  sorry\n', text)
    p = os.path.join(wd, f"{tag}.lean"); open(p, "w").write(t2)
    try:
        r = subprocess.run(["lake", "env", "lean", p], cwd=env_repo, env=env, capture_output=True, text=True, timeout=900)
    except subprocess.TimeoutExpired:
        return "timeout", None
    out = re.sub(r"(?m)^\S+\.lean:\d+:\d+: ", "@ ", r.stdout + r.stderr).strip()
    ok = (r.returncode == 0 and not any(l.startswith("@ error") for l in out.splitlines())
          and re.search(r"declaration uses ['`]sorry", out) is not None and goal_block(out) is not None)
    return ("ok" if ok else "fail"), out


def one(i_rel):
    i, rel = i_rel
    sm, om = trace(M[rel]["text"], f"m{i}")
    sp, op = trace(P[rel]["text"], f"p{i}")
    for t in (f"m{i}", f"p{i}"):
        try: os.remove(os.path.join(wd, t + ".lean"))
        except OSError: pass
    return sm, sp, (goal_block(om) == goal_block(op) and goal_block(om) is not None), om, op, rel


def goal_block(out):
    """trace_state output between the `<<GOAL` and `GOAL>>` trace markers."""
    if out is None: return None
    m = re.search(r"<<GOAL\s*\n(.*?)\n[^\n]*GOAL>>", out, re.S)
    if not m: return None
    g = "\n".join(l.rstrip() for l in m.group(1).splitlines()).strip()
    return g if "⊢" in g else None


def msg_kinds(out):
    return collections.Counter(re.match(r"@ (\w+)", l).group(1) for l in (out or "").splitlines() if re.match(r"@ \w+", l))


def first_err(out):
    if out is None: return "(timeout)"
    for l in out.splitlines():
        if l.startswith("@ error"):
            return re.sub(r"`[^`]*`", "`_`", l[2:])[:70]
    return "(no error line)"


USABLE = []
C = collections.Counter(); DIFFK = collections.Counter(); TOKD = collections.Counter(); FAILK = collections.Counter()
with cf.ThreadPoolExecutor(int(jobs)) as ex:
    for sm, sp, same, om, op, rel in ex.map(one, enumerate(rels)):
        if sm == "ok" and sp == "ok" and same: USABLE.append(rel)
        C[f"module_{sm}"] += 1; C[f"plain_{sp}"] += 1
        if sm == "ok" and sp == "ok":
            C["both_ok"] += 1; C["identical_goal"] += same
            if not same:
                gm, gp = goal_block(om), goal_block(op)
                C["diff_goal_identical_other_msgs" if gm == gp and gm else "diff_goal_text"] += 1
                if gm == gp and gm:
                    km, kp = msg_kinds(om), msg_kinds(op)
                    for k in set(km) | set(kp):
                        if km[k] != kp[k]: DIFFK[f"msgcount_{k} module={km[k]} plain={kp[k]}"] += 1
                if gm != gp:
                    tm, tp = set(re.findall(r"\S+", gm or "")), set(re.findall(r"\S+", gp or ""))
                    for t in list(tm - tp)[:3]: TOKD["module_only " + t[:40]] += 1
                    for t in list(tp - tm)[:3]: TOKD["plain_only " + t[:40]] += 1
                    DIFFK["lines_m_vs_p %s" % ("same_len" if gm and gp and len(gm.splitlines()) == len(gp.splitlines()) else "len_diff")] += 1
        if sm != "ok": FAILK["module " + first_err(om)] += 1
        if sp != "ok": FAILK["plain " + first_err(op)] += 1
print("FAILK", json.dumps(FAILK.most_common(12), ensure_ascii=False))
print("TOKD_PRIVATE_LOG", json.dumps(TOKD.most_common(20), ensure_ascii=False))
print("DIFFK", json.dumps(DIFFK.most_common(4)))
print("DPFULL", json.dumps({"n": len(rels), **dict(sorted(C.items()))}))
if len(sys.argv) > 7:                                   # private: rel names of the usable keys (mode 600)
    fd = os.open(sys.argv[7], os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: f.write("\n".join(sorted(USABLE)) + "\n")
