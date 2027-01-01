"""Euler launcher for the bundle's unchanged search harness (Prover-Euler).

Replaces only Zahedi's host-specific worker shell (multi_worker.py: /tmp paths, host CPU
ledger, nvidia-smi foreign-PID probe): Slurm gives an exclusive card, so none of those
apply. TheoremSearch (search.py), Driver (driver_py.py), mktemp.py and EvalPolicy
(eval_policy.py) are imported from the bundle byte-for-byte and called exactly as
multi_worker.py calls them (max_exp=8, k=8, clock 1800 s, tactic timeout 10 s,
per-theorem seed crc32(f"{seed}|{rel}|{decl}") applied inside TheoremSearch.run).
C1b: --max-exp sets the expansion budget B of the cost ladder; --trace logs REPL transitions for the closed-subgoal
pairs (pe_c1b_pairs.py).

Usage: pe_search.py --bundle B --repo R --ckpt CKPT.pt --targets T.jsonl --env-repo E
                    --toolchain-bin TC --workdir W --out OUT.jsonl --seed 41
                    [--select SEL.txt] [--shard i/n] [--bound-s S] [--label L]
Item-level results go only to OUT (mode 600); stdout gets aggregates.
"""
import argparse, json, os, sys, time

ap = argparse.ArgumentParser()
for a in ("bundle", "repo", "ckpt", "targets", "env_repo", "toolchain_bin", "workdir", "out"):
    ap.add_argument("--" + a.replace("_", "-"), dest=a, required=True)
ap.add_argument("--seed", type=int, default=None)
ap.add_argument("--seeds", default=None, help="comma list: several attempts per target (C1 pool: 101,102,103,104)")
ap.add_argument("--slots", default=None, help="lo:hi slot range of a C1 targets file (field 'slot')")
ap.add_argument("--resume", action="store_true",
                help="skip (rel, decl, seed) items already in --out (rerun after a crash; per-search seeding makes this exact)")
ap.add_argument("--select", default=None, help="file of rel names to keep (in roster order)")
ap.add_argument("--shard", default="0/1")
ap.add_argument("--bound-s", dest="bound_s", type=float, default=1e12)
ap.add_argument("--label", default="")
ap.add_argument("--device", default="cuda")
ap.add_argument("--max-exp", dest="max_exp", type=int, default=8, help="expansion budget B (C1b ladder: 16 or 8)")
ap.add_argument("--r-test", dest="r_test", type=int, default=3,
                help="R-LN test-time loop count (probe 1 Part B); cached decoder only; default 3 = the frozen eval depth")
ap.add_argument("--decoder", choices=["frozen", "cached", "jan"], default="frozen",
                help="frozen = the bundle's EvalPolicy.sample (default); cached = pe_kvpolicy KV-cached loop (director 29 Dec); "
                     "jan = jan/jpolicy.JanPolicy for January runner checkpoints: --ckpt is a weights file inside a jtrain "
                     "run directory (weights_avg3.pt or weights.pt, next to spec.json and vocab.json)")
ap.add_argument("--timers", action="store_true", help="record wall time in sampling / REPL calls / cold verification")
ap.add_argument("--trace", action="store_true",
                help="C1b: record every REPL transition (state, tactic, status, next state) of the search; stored "
                     "only for searches that reach a close. Pure observation: driver calls are wrapped, never altered")
ap.add_argument("--driver-body", dest="driver_body", default=None,
                help="Lean 4.37 harness (recipe Addenda 4-5): use this driver body instead of the bundle's (the "
                     "error-capture port: E replies carry the Lean error text; decisions unchanged)")
ap.add_argument("--log-fail", dest="log_fail", action="store_true",
                help="January EI dumps (Addendum 5): record every tactic call as (goal, tactic, status, error text) for "
                     "rejected calls and (goal, tactic, next goal) for applied ones, so failures and on-path recovery "
                     "pairs can be rebuilt offline. Private (OUT is mode 600). Pure observation: calls are wrapped")
A = ap.parse_args()

sys.path.insert(0, os.path.join(A.bundle, "code/evaldev"))
sys.path.insert(0, os.path.join(A.bundle, "code/anc12"))
sys.path.insert(0, A.repo)
from eval_policy import EvalPolicy  # noqa: E402
from search import TheoremSearch  # noqa: E402
if A.driver_body:                              # 4.37 harness: error-capture driver body + compatibility shim
    import mktemp  # noqa: E402  (build_temp reads mktemp.BODY at call time)
    import search as _search_mod  # noqa: E402
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import pe_lean437  # noqa: E402
    mktemp.BODY = open(A.driver_body).read()
    pe_lean437.apply(_search_mod, mktemp)

targets = [json.loads(l) for l in open(A.targets)]
if A.select:
    keep = set(open(A.select).read().split())
    targets = [t for t in targets if t["rel"] in keep]
if A.slots:
    lo, hi = map(int, A.slots.split(":"))
    targets = [t for t in targets if lo <= t["slot"] < hi]
if os.environ.get("PE_ALLOWED_SLOTS"):         # C1b claim-once pieces (Amendment 1d): search only claimed slot ranges
    rng_ = [tuple(map(int, x.split(":"))) for x in os.environ["PE_ALLOWED_SLOTS"].split(",")]
    targets = [t for t in targets if any(lo <= t["slot"] < hi for lo, hi in rng_)]
seeds = [int(s) for s in A.seeds.split(",")] if A.seeds else [A.seed]
items = [(t, s) for t in targets for s in seeds]          # target-major: the 4 attempts of a target together
i, n = map(int, A.shard.split("/"))
mine = [it for j, it in enumerate(items) if j % n == i]
have = set()
if A.resume and os.path.exists(A.out):
    have = {(r["rel"], r["decl"], r["search_seed"]) for r in map(json.loads, open(A.out))}
os.makedirs(A.workdir, exist_ok=True)
t_start = time.time()
if A.decoder == "jan":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "jan"))
    from jpolicy import JanPolicy  # noqa: E402
    pol = JanPolicy(os.path.dirname(os.path.abspath(A.ckpt)), weights=os.path.basename(A.ckpt), device=A.device,
                    r_test=A.r_test)
elif A.decoder == "cached":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from pe_kvpolicy import CachedPolicy  # noqa: E402
    pol = CachedPolicy(A.ckpt, device=A.device, cached=True, r_test=A.r_test)
else:
    assert A.r_test == 3, "--r-test needs --decoder cached"
    pol = EvalPolicy(A.ckpt, device=A.device)
print(json.dumps({"decoder": A.decoder, "policy": type(pol).__name__, "r_test": A.r_test}), flush=True)


def attach_timers(ts):
    """Wrap (never alter) the policy's sample, the driver's REPL calls and the cold verifier with wall timers."""
    T = {"sample_s": 0.0, "sample_calls": 0, "repl_s": 0.0, "repl_calls": 0, "verify_s": 0.0, "start_s": 0.0}

    def timed(fn, key, cnt=None):
        def w(*a, **k):
            t0 = time.perf_counter()
            try:
                return fn(*a, **k)
            finally:
                if pol.dev.type == "cuda" and key == "sample_s":
                    torch.cuda.synchronize()
                T[key] += time.perf_counter() - t0
                if cnt:
                    T[cnt] += 1
        return w
    import torch
    ts.pol = type("P", (), {})()
    ts.pol.sample = timed(pol.sample, "sample_s", "sample_calls"); ts.pol.dev = pol.dev
    for n in ("tactic", "undo", "reset"):
        setattr(ts.d, n, timed(getattr(ts.d, n), "repl_s", "repl_calls"))
    for n in ("start", "initial", "restart"):
        setattr(ts.d, n, timed(getattr(ts.d, n), "start_s"))
    ts._verify = timed(ts._verify, "verify_s")
    return T


def attach_trace(d):
    """Wrap the bundle Driver's navigation calls to log transitions. The search code and its calls are unchanged;
    each wrapper returns exactly what the original returned. cur = goal list the driver is at (None = unknown)."""
    T = {"cur": None, "states": {}, "edges": set()}

    def sid(goals):
        k = "\x00".join(goals)
        if k not in T["states"]:
            T["states"][k] = len(T["states"])
        return T["states"][k]
    o_init, o_tac, o_undo, o_reset, o_restart = d.initial, d.tactic, d.undo, d.reset, d.restart

    def initial(*a, **k):
        g = o_init(*a, **k); T["cur"] = list(g) if g is not None else None; return g

    def tactic(text):
        st, g = o_tac(text)
        pre = T["cur"]
        if st == "O" and g is not None:
            if pre is not None:
                T["edges"].add((sid(pre), text, "O", sid(list(g))))
            T["cur"] = list(g)
        elif st == "C":
            if pre is not None:
                T["edges"].add((sid(pre), text, "C", -1))
            T["cur"] = None
        elif st is None:
            T["cur"] = None
        return st, g          # E / P / B: driver stays at the node state

    def undo():
        st, g = o_undo(); T["cur"] = list(g) if st == "O" and g is not None else None; return st, g

    def reset():
        st, g = o_reset(); T["cur"] = list(g) if st == "O" and g is not None else None; return st, g

    def restart(*a, **k):
        T["cur"] = None; return o_restart(*a, **k)
    d.initial, d.tactic, d.undo, d.reset, d.restart = initial, tactic, undo, reset, restart
    return T


def attach_failog(d, cap=4000):
    """Wrap the Driver's navigation calls (results returned unchanged) to log tactic calls at the current state.
    E replies of the 4.37 driver carry the error text as their single payload blob."""
    L = {"cur": None, "calls": [], "dropped": 0}
    o_init, o_tac, o_undo, o_reset, o_restart = d.initial, d.tactic, d.undo, d.reset, d.restart

    def initial(*a, **k):
        g = o_init(*a, **k); L["cur"] = list(g) if g is not None else None; return g

    def tactic(text):
        st, g = o_tac(text)
        pre = "\n".join(L["cur"]) if L["cur"] is not None else None
        rec = {"goal": pre, "tactic": text, "status": st}
        if st == "E":
            rec["err"] = g[0] if g else ""
        elif st == "O" and g is not None:
            rec["next"] = "\n".join(g)
        if len(L["calls"]) < cap:
            L["calls"].append(rec)
        else:
            L["dropped"] += 1
        if st == "O" and g is not None:
            L["cur"] = list(g)
        elif st not in ("E", "P", "B"):
            L["cur"] = None
        return st, g

    def undo():
        st, g = o_undo(); L["cur"] = list(g) if st == "O" and g is not None else None; return st, g

    def reset():
        st, g = o_reset(); L["cur"] = list(g) if st == "O" and g is not None else None; return st, g

    def restart(*a, **k):
        L["cur"] = None; return o_restart(*a, **k)
    d.initial, d.tactic, d.undo, d.reset, d.restart = initial, tactic, undo, reset, restart
    return L


done = ver = sol = 0
with open(A.out, "a") as rf:
    os.chmod(A.out, 0o600)
    for j, (t, seed) in enumerate(mine):
        if (t["rel"], t["decl"], seed) in have:
            continue
        remaining = A.bound_s - (time.time() - t_start)
        if remaining < 300:
            break
        ts = TheoremSearch(pol, A.env_repo, A.toolchain_bin, A.workdir, tag=f"s{i}_{j}",
                           max_exp=A.max_exp, k=8, clock_s=min(1800.0, remaining - 120.0),
                           tac_timeout=10.0)
        tr = attach_trace(ts.d) if A.trace else None
        tm = attach_timers(ts) if A.timers else None
        fl = attach_failog(ts.d) if A.log_fail else None
        res = ts.run(t["text"], sample_seed=seed, rel=t["rel"], decl=t["decl"])
        if tr is not None and res.get("solved_at") is not None:          # private: transitions of a closed search
            res["trace"] = {"states": [k.split("\x00") for k, _ in sorted(tr["states"].items(), key=lambda kv: kv[1])],
                            "edges": sorted(tr["edges"], key=lambda e: (e[0], e[1], e[3]))}
        if fl is not None:                                                 # private: EI search-trace sidecar
            res["fail_log"] = {"calls": fl["calls"], "dropped": fl["dropped"]}
        res["max_exp"] = A.max_exp
        res["decoder"] = A.decoder
        res["r_test"] = A.r_test
        if tm is not None:
            res["timers"] = {k: round(v, 3) for k, v in tm.items()}
        fp = os.path.join(A.workdir, f"found_s{i}_{j}.json")       # written by TheoremSearch on a close
        if os.path.exists(fp):
            res["found"] = json.load(open(fp))                         # private: tactics + verified flag
        res.update(rel=t["rel"], decl=t["decl"], checkpoint=A.label or os.path.basename(os.path.dirname(A.ckpt)),
                   search_seed=seed, slot=t.get("slot"), shard=A.shard, host=os.uname().nodename)
        rf.write(json.dumps(res) + "\n"); rf.flush()
        done += 1; sol += res.get("solved_at") is not None; ver += bool(res.get("verified"))
print(json.dumps({"shard": A.shard, "assigned": len(mine), "done": done, "solved": sol,
                  "verified": ver, "wall_s": round(time.time() - t_start, 1)}), flush=True)
