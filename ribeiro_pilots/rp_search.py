"""Ribeiro pilots V and N launcher (specs ribeiro_pilotN_search_tricks_spec.md, ribeiro_pilotV_value_spec.md).
Derived from prover_euler/pe_search.py (bc1824e9): the bundle's TheoremSearch, Driver, mktemp and EvalPolicy are
imported byte-for-byte and called as pe_search calls them (max_exp 8, k 8, clock 1,800 s, tactic timeout 10 s,
per-theorem seed applied inside TheoremSearch.run). Decoder K (pe_kvpolicy.CachedPolicy) in every arm.

Arms:  base  - K, no change (also the hwcmp50 gate)
       cyc   - rp_trace.attach(cyc=True): cycle-closing tactics are discarded as tactic errors
       div   - rp_policy.DivPolicy (Gumbel-Top-k first token, --cap, row 0 greedy)
       both  - cyc + div
       value - rp_hooks.install_value_priority with --head and --lam (pilot V)
--trace-all: record every transition of every search (pilot V trace searches; private output only).
--join-probe: record which goal join TheoremSearch passes to pol.sample (binds rp_value.JOIN at Amendment 1).
--select-split F:PART: keep only (rel, decl) pairs of PART ('trace' | 'lambda_slice') of ribeiro_pilotV_split.json.
Item-level results go only to --out (mode 600); stdout gets aggregates.
Usage: rp_search.py --bundle B --repo R --pe-dir PE --ckpt CKPT.pt --targets T.jsonl --env-repo E --toolchain-bin TC
                    --workdir W --out OUT.jsonl --seed 41 --arm base [--shard i/n] [--select SEL] [--label L] ..."""
import argparse, json, os, sys, time

ap = argparse.ArgumentParser()
for a in ("bundle", "repo", "pe_dir", "ckpt", "targets", "env_repo", "toolchain_bin", "workdir", "out"):
    ap.add_argument("--" + a.replace("_", "-"), dest=a, required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--arm", choices=["base", "cyc", "div", "both", "value"], required=True)
ap.add_argument("--cap", type=int, default=2)
ap.add_argument("--lam", type=float, default=None)
ap.add_argument("--head", default=None, help="value head state_dict (.pt) for --arm value")
ap.add_argument("--trace-all", dest="trace_all", action="store_true")
ap.add_argument("--join-probe", dest="join_probe", action="store_true")
ap.add_argument("--select", default=None, help="file of rel names to keep (e.g. the hwcmp50 roster)")
ap.add_argument("--select-split", dest="select_split", default=None)
ap.add_argument("--limit", type=int, default=None, help="first N targets after selection (smoke tests)")
ap.add_argument("--shard", default="0/1")
ap.add_argument("--resume", action="store_true")
ap.add_argument("--bound-s", dest="bound_s", type=float, default=1e12)
ap.add_argument("--label", default="")
ap.add_argument("--device", default="cuda")
A = ap.parse_args()
assert A.arm != "value" or (A.head and A.lam is not None), "--arm value needs --head and --lam"

here = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(A.bundle, "code/evaldev"), os.path.join(A.bundle, "code/anc12"), A.repo, A.pe_dir, here):
    sys.path.insert(0, p)
import torch  # noqa: E402
from search import TheoremSearch  # noqa: E402
import rp_trace  # noqa: E402

targets = [json.loads(l) for l in open(A.targets)]
targets = [t for t in targets if t.get("eligible", True)]
if A.select:
    keep = set(open(A.select).read().split())
    targets = [t for t in targets if t["rel"] in keep]
if A.select_split:
    fn, part = A.select_split.rsplit(":", 1)
    keep = {tuple(x) for x in json.load(open(fn))[part]}
    targets = [t for t in targets if (t["rel"], t["decl"]) in keep]
if A.limit:
    targets = targets[:A.limit]
i, n = map(int, A.shard.split("/"))
mine = [t for j, t in enumerate(targets) if j % n == i]
have = set()
if A.resume and os.path.exists(A.out):
    have = {(r["rel"], r["decl"], r["search_seed"]) for r in map(json.loads, open(A.out))}
os.makedirs(A.workdir, exist_ok=True)

if A.arm in ("div", "both"):
    from rp_policy import DivPolicy
    pol = DivPolicy(A.ckpt, device=A.device, cap=A.cap)
else:
    from rp_policy import CountingPolicy
    pol = CountingPolicy(A.ckpt, device=A.device)
scorer = None
if A.arm == "value":
    import rp_value, rp_hooks
    sd = torch.load(A.head, map_location="cpu")
    head = rp_value.ValueHead(sd["ln.weight"].shape[0]); head.load_state_dict(sd)
    scorer = rp_value.Scorer(pol, head)
print(json.dumps({"arm": A.arm, "policy": type(pol).__name__, "cap": A.cap if A.arm in ("div", "both") else None,
                  "lam": A.lam, "n_targets": len(mine)}), flush=True)

probe = {"calls": 0, "join_nn": 0, "join_n": 0, "other": 0}
t_start = time.time(); done = ver = sol = 0
with open(A.out, "a") as rf:
    os.chmod(A.out, 0o600)
    for j, t in enumerate(mine):
        if (t["rel"], t["decl"], A.seed) in have:
            continue
        remaining = A.bound_s - (time.time() - t_start)
        if remaining < 300:
            break
        ts = TheoremSearch(pol, A.env_repo, A.toolchain_bin, A.workdir, tag=f"s{i}_{j}",
                           max_exp=8, k=8, clock_s=min(1800.0, remaining - 120.0), tac_timeout=10.0)
        T = rp_trace.attach(ts.d, trace=A.trace_all, cyc=A.arm in ("cyc", "both"))
        if A.join_probe:
            o_sample = ts.pol.sample

            def sample(goal, *a, _o=o_sample, _T=T, **k):
                cur = _T["cur"]
                if cur is not None:
                    probe["calls"] += 1
                    probe["join_nn"] += "\n\n".join(cur) == goal
                    probe["join_n"] += "\n".join(cur) == goal
                    probe["other"] += "\n\n".join(cur) != goal and "\n".join(cur) != goal
                return _o(goal, *a, **k)
            ts.pol = type("P", (), {"sample": staticmethod(sample), "dev": pol.dev})()
        if scorer is not None:
            rp_hooks.install_value_priority(ts, scorer, A.lam)
        st0 = dict(pol.stats)
        res = ts.run(t["text"], sample_seed=A.seed, rel=t["rel"], decl=t["decl"])
        res["arm"] = A.arm
        res["rp"] = {"cyc_discards": T["cyc_discards"], "cyc_root": T["cyc_root"], "open_results": T["open_results"],
                     **{k: pol.stats[k] - st0[k] for k in pol.stats}}
        if A.trace_all:
            res["trace"] = rp_trace.export(T)                     # private: every transition of this search
        fp = os.path.join(A.workdir, f"found_s{i}_{j}.json")
        if os.path.exists(fp):
            res["found"] = json.load(open(fp))
        res.update(rel=t["rel"], decl=t["decl"], checkpoint=A.label or os.path.basename(os.path.dirname(A.ckpt)),
                   search_seed=A.seed, shard=A.shard, host=os.uname().nodename, lam=A.lam,
                   cap=A.cap if A.arm in ("div", "both") else None)
        rf.write(json.dumps(res) + "\n"); rf.flush()
        done += 1; sol += res.get("solved_at") is not None; ver += bool(res.get("verified"))
print(json.dumps({"shard": A.shard, "arm": A.arm, "assigned": len(mine), "done": done, "solved": sol,
                  "verified": ver, "wall_s": round(time.time() - t_start, 1),
                  **({"join_probe": probe} if A.join_probe else {})}), flush=True)
