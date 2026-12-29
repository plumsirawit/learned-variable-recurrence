"""Euler launcher for the bundle's unchanged search harness (Prover-Euler).

Replaces only Zahedi's host-specific worker shell (multi_worker.py: /tmp paths, host CPU
ledger, nvidia-smi foreign-PID probe): Slurm gives an exclusive card, so none of those
apply. TheoremSearch (search.py), Driver (driver_py.py), mktemp.py and EvalPolicy
(eval_policy.py) are imported from the bundle byte-for-byte and called exactly as
multi_worker.py calls them (max_exp=8, k=8, clock 1800 s, tactic timeout 10 s,
per-theorem seed crc32(f"{seed}|{rel}|{decl}") applied inside TheoremSearch.run).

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
A = ap.parse_args()

sys.path.insert(0, os.path.join(A.bundle, "code/evaldev"))
sys.path.insert(0, os.path.join(A.bundle, "code/anc12"))
sys.path.insert(0, A.repo)
from eval_policy import EvalPolicy  # noqa: E402
from search import TheoremSearch  # noqa: E402

targets = [json.loads(l) for l in open(A.targets)]
if A.select:
    keep = set(open(A.select).read().split())
    targets = [t for t in targets if t["rel"] in keep]
if A.slots:
    lo, hi = map(int, A.slots.split(":"))
    targets = [t for t in targets if lo <= t["slot"] < hi]
seeds = [int(s) for s in A.seeds.split(",")] if A.seeds else [A.seed]
items = [(t, s) for t in targets for s in seeds]          # target-major: the 4 attempts of a target together
i, n = map(int, A.shard.split("/"))
mine = [it for j, it in enumerate(items) if j % n == i]
have = set()
if A.resume and os.path.exists(A.out):
    have = {(r["rel"], r["decl"], r["search_seed"]) for r in map(json.loads, open(A.out))}
os.makedirs(A.workdir, exist_ok=True)
t_start = time.time()
pol = EvalPolicy(A.ckpt, device=A.device)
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
                           max_exp=8, k=8, clock_s=min(1800.0, remaining - 120.0),
                           tac_timeout=10.0)
        res = ts.run(t["text"], sample_seed=seed, rel=t["rel"], decl=t["decl"])
        fp = os.path.join(A.workdir, f"found_s{i}_{j}.json")       # written by TheoremSearch on a close
        if os.path.exists(fp):
            res["found"] = json.load(open(fp))                         # private: tactics + verified flag
        res.update(rel=t["rel"], decl=t["decl"], checkpoint=A.label or os.path.basename(os.path.dirname(A.ckpt)),
                   search_seed=seed, slot=t.get("slot"), shard=A.shard, host=os.uname().nodename)
        rf.write(json.dumps(res) + "\n"); rf.flush()
        done += 1; sol += res.get("solved_at") is not None; ver += bool(res.get("verified"))
print(json.dumps({"shard": A.shard, "assigned": len(mine), "done": done, "solved": sol,
                  "verified": ver, "wall_s": round(time.time() - t_start, 1)}), flush=True)
