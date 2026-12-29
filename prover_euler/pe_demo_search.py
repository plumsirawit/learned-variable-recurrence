"""Website demo: record full search trees of R-LN-21M s1 (pass-4) on 16 hand-written, non-benchmark theorems
(director request, 29 Dec). The frozen harness runs unchanged (TheoremSearch: S3 best-first, 8 expansions,
k = 8, T = 1, cap 192, 10 s / 1,800 s, search seed 41, cold full-file verifier). Recording is done from
outside, without changing harness code:
  * the policy object is wrapped: every sample() call logs the exact model input (the goal text after the
    policy's own last-1,200-character window) and the returned candidates (tactic, summed log-prob);
  * the driver's tactic() is wrapped to log each candidate's status; calls made while the search replays a
    path (_reach) are flagged and excluded.
Outcomes: closed (C) / new_goals (O, unseen state) / duplicate (O, state already seen) / error (E, P, N, B) /
timeout (no reply in 10 s) / rejected (harness filter: sorry, admit, native_decide) / not_tried (the search
stopped the expansion first, e.g. after a close). The frozen driver reports status only, so error_head is
obtained afterwards by cold re-elaboration of the path plus the candidate (marked error_head_source).
The greedy root tactic is computed after each search with k = 1 (row 0 of EvalPolicy is greedy), so it cannot
perturb the search's RNG stream.
Usage: pe_demo_search.py BUNDLE REPO CKPT ENV_REPO TC_BIN WORKDIR OUT.json META.json
"""
import concurrent.futures as cf, hashlib, json, os, re, subprocess, sys, time
bundle, repo, ckpt, env_repo, tc, work, out_p, meta_p = sys.argv[1:9]
sys.path.insert(0, os.path.join(bundle, "code/evaldev")); sys.path.insert(0, os.path.join(bundle, "code/anc12"))
sys.path.insert(0, repo)
import torch
from eval_policy import EvalPolicy, GOAL
from search import TheoremSearch, REJECT

THEOREMS = [
    ("demo_add_zero", "(n : ℕ) : n + 0 = n"),
    ("demo_and_swap", "(p q : Prop) (h : p ∧ q) : q ∧ p"),
    ("demo_le_add", "(a b : ℕ) : a ≤ a + b"),
    ("demo_mul_comm", "(a b : ℕ) : a * b = b * a"),
    ("demo_sq_nonneg", "(x : ℝ) : 0 ≤ x ^ 2"),
    ("demo_or_swap", "(p q : Prop) (h : p ∨ q) : q ∨ p"),
    ("demo_sub_self", "(a : ℤ) : a - a = 0"),
    ("demo_two_mul", "(n : ℕ) : 2 * n = n + n"),
    ("demo_even_add", "(m n : ℕ) (hm : Even m) (hn : Even n) : Even (m + n)"),
    ("demo_abs_nonneg", "(x : ℝ) : 0 ≤ |x|"),
    ("demo_sq_sum", "(a b : ℝ) : (a + b) ^ 2 ≤ 2 * (a ^ 2 + b ^ 2)"),
    ("demo_amgm", "(a b : ℝ) : a * b ≤ (a ^ 2 + b ^ 2) / 2"),
    ("demo_gauss", "(n : ℕ) : ∑ i ∈ Finset.range (n + 1), i = n * (n + 1) / 2"),
    ("demo_odd_prime", "(p : ℕ) (hp : p.Prime) (h2 : p ≠ 2) : Odd p"),
    ("demo_sqrt_two", ": Irrational (Real.sqrt 2)"),
    ("demo_sq_mod_four", "(n : ℕ) : n ^ 2 % 4 = 0 ∨ n ^ 2 % 4 = 1"),
]
HEADER = "import Mathlib\n\n"
STATUS = {"C": "closed", "E": "error", "P": "error", "N": "error", "B": "error"}
DESC = {"E": "tactic failed (driver status E)", "P": "parse error (driver status P)",
        "N": "no goals but proof incomplete (driver status N)", "B": "bad command (driver status B)"}


def text_of(name, stmt):
    return f"{HEADER}theorem {name} {stmt} := by\n  sorry\n"


class Recorder:
    def __init__(self, pol):
        self.pol, self.dev, self.log = pol, pol.dev, []

    def sample(self, goal, k=8, temp=1.0, **kw):
        cands = self.pol.sample(goal, k=k, temp=temp, **kw)
        self.log.append({"goal": goal, "model_input": goal[-GOAL:] if len(goal) > GOAL else goal,
                         "cands": cands, "tried": {}})
        return cands


def env_path():
    e = dict(os.environ); e["PATH"] = tc + ":" + e.get("PATH", ""); return e


def cold_error(job):
    """Re-elaborate the path + candidate in a fresh file; return the first error message (<= 200 chars)."""
    i, name, stmt, path, cand = job
    body = "".join("  " + ln + "\n" for t in path + [cand] for ln in t.split("\n"))
    f = os.path.join(work, f"err_{i}.lean")
    open(f, "w").write(f"{HEADER}theorem {name} {stmt} := by\n{body}")
    try:
        p = subprocess.run(["lake", "env", "lean", f], cwd=env_repo, env=env_path(), capture_output=True,
                           text=True, timeout=120, stdin=subprocess.DEVNULL)
        out = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return i, "cold re-elaboration timed out (120 s)"
    finally:
        os.path.exists(f) and os.remove(f)
    m = re.search(r":\d+:\d+: error: (.*?)(?=\n\S+:\d+:\d+: |\Z)", out, re.S)
    return i, (" ".join(m.group(1).split())[:200] if m else None)


os.makedirs(work, exist_ok=True)
pol = EvalPolicy(ckpt, device="cuda" if torch.cuda.is_available() else "cpu")
results, err_jobs, t_all = [], [], time.time()
for name, stmt in THEOREMS:
    rec = Recorder(pol)
    ts = TheoremSearch(rec, env_repo, tc, work, tag=name, max_exp=8, k=8, clock_s=1800.0, tac_timeout=10.0)
    state = {"replay": 0}
    reach0, tac0 = ts._reach, ts.d.tactic
    def reach(node, depth=0, _r=reach0):
        state["replay"] += 1
        try:
            return _r(node, depth)
        finally:
            state["replay"] -= 1
    def tactic(t, _t=tac0):
        st, goals = _t(t)
        if not state["replay"] and rec.log:
            rec.log[-1]["tried"][t] = (st, goals)
        return st, goals
    ts._reach, ts.d.tactic = reach, tactic
    t0 = time.time()
    res = ts.run(text_of(name, stmt), sample_seed=41, rel=f"demo/{name}.lean", decl=name)
    fp = os.path.join(work, f"found_{name}.json")
    found = json.load(open(fp)) if os.path.exists(fp) else None
    # ---- tree reconstruction (mirrors the search's own seen-set semantics) ----
    nodes, id_of, paths = [], {}, {}
    root = ts.root_text if hasattr(ts, "root_text") else None
    if root is not None:
        id_of[root] = 0; paths[0] = []
        nodes.append({"id": 0, "parent": None, "tactic_from_parent": None,
                      "model_input_goal": root[-GOAL:] if len(root) > GOAL else root, "expanded": False,
                      "expansions": 0, "candidates": []})
    for e_i, ex in enumerate(rec.log):
        nid = id_of[ex["goal"]]
        n = nodes[nid]; n["expanded"] = True; n["expansions"] += 1
        for t, l in ex["cands"]:
            c = {"expansion": n["expansions"], "tactic": t, "logprob": round(float(l), 6), "outcome": None,
                 "error_head": None, "child": None}
            if any(b in t for b in REJECT):
                c["outcome"] = "rejected"
            elif t not in ex["tried"]:
                c["outcome"] = "not_tried"
            else:
                st, goals = ex["tried"][t]
                if st is None:
                    c["outcome"] = "timeout"
                elif st == "O":
                    g = "\n".join(goals)
                    if g in id_of:
                        c["outcome"] = "duplicate"
                    else:
                        cid = len(nodes); id_of[g] = cid; paths[cid] = paths[nid] + [t]
                        nodes.append({"id": cid, "parent": nid, "tactic_from_parent": t,
                                      "model_input_goal": g[-GOAL:] if len(g) > GOAL else g,
                                      "expanded": False, "expansions": 0, "candidates": []})
                        c["outcome"], c["child"] = "new_goals", cid
                else:
                    c["outcome"] = STATUS.get(st, "error")
                    if c["outcome"] == "error":
                        c["error_head"] = DESC.get(st, f"driver status {st}")
                        c["error_head_source"] = "driver_status"
                        err_jobs.append((len(err_jobs), name, stmt, paths[nid], t, (len(results), nid, len(n["candidates"]))))
            n["candidates"].append(c)
    g1 = pol.sample(root, k=1) if root else []
    greedy = g1[0] if g1 else None
    results.append({"name": name, "statement": f"theorem {name} {stmt}", "verified": bool(res.get("verified")),
                    "solved_in_search": res.get("solved_at") is not None, "solved_at_expansion": res.get("solved_at"),
                    "proof": ("by\n" + "\n".join("  " + x for x in found["tactics"])) if found and found.get("verified") else None,
                    "greedy_root": {"tactic": greedy[0], "logprob": round(float(greedy[1]), 6)} if greedy else None,
                    "expansions": res.get("expansions"), "wall_s": round(time.time() - t0, 1),
                    "startup_ok": root is not None, "nodes": nodes})
    print(json.dumps({"theorem": name, "verified": results[-1]["verified"], "nodes": len(nodes),
                      "wall_s": results[-1]["wall_s"]}), flush=True)
def build_out():
    meta = json.load(open(meta_p))
    out = {"model": "R-LN-21M, training seed 1, pass-4 (Programme C frozen checkpoint)",
           "checkpoint_sha256": hashlib.sha256(open(ckpt, "rb").read()).hexdigest(),
           "encoder_metadata_sha256": hashlib.sha256(open(meta_p, "rb").read()).hexdigest(),
           "encoder": {"embedding_rows": 435, "goal_window_chars": GOAL, "tactic_cap_chars": 192, "goal_join": "\\n"},
           "environment": {"lean": "v4.37.0-rc2", "mathlib": "0c200c9b54fe785fbaeea52be8f47c60245788bc",
                           "repl": "7cd717a51e67c03a812db605c9a3478b3c1d6bce", "header": "import Mathlib",
                           "harness": "Zahedi driver bundle 7aa290c5 (search.py 2b00c34b), unchanged"},
           "settings": {"search": "S3 best-first, priority = cumulative log-prob, re-expansion penalty 2.0",
                        "expansions": 8, "k": 8, "temperature": 1.0, "row0": "greedy", "generation_cap_chars": 192,
                        "tactic_timeout_s": 10, "theorem_clock_s": 1800, "search_seed": 41,
                        "seeding": "crc32(f'41|demo/<name>.lean|<name>') per theorem",
                        "verification": "independent cold full-file lake env lean; error or sorry warning = fail",
                        "device": str(pol.dev), "torch": torch.__version__},
           "goal_rendering": "Lean Meta.ppGoal at width 120, goals joined with a single newline, model sees the last 1,200 characters",
           "logprob": "sum of per-character log-probabilities of the sampled tactic, including the end-of-tactic token",
           "outcomes": {"closed": "tactic closed all goals", "new_goals": "goals remain, unseen state (child node)",
                        "duplicate": "goals remain, state already in the tree", "error": "Lean rejected the tactic",
                        "timeout": "no reply within 10 s", "rejected": "harness filter (sorry/admit/native_decide)",
                        "not_tried": "the expansion stopped first (e.g. after a close)"},
           "solved": f"{sum(r['verified'] for r in results)}/{len(results)}",
           "wall_s": round(time.time() - t_all, 1), "theorems": results}
    return out
# ---- write the searches first, so a late failure cannot lose them ----
out = build_out(); out["error_heads"] = "pending"
json.dump(out, open(out_p + ".partial", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"partial_written": True, "solved": out["solved"], "error_heads_todo": len(err_jobs)}), flush=True)
# ---- cold error heads (parallel CPU). Workers from the job's own CPU set, capped by memory: each cold
# `lake env lean` imports Mathlib (several GB), so ~3 at a time fit the 32 GB job. ----
n_workers = max(1, min(len(os.sched_getaffinity(0)) - 1, int(os.environ.get("DEMO_HEAD_WORKERS", "3"))))
with cf.ProcessPoolExecutor(max_workers=n_workers) as ex:
    heads = dict(ex.map(cold_error, [j[:5] for j in err_jobs]))
for j in err_jobs:
    ri, nid, ci = j[5]
    h = heads.get(j[0])
    if h:
        c = results[ri]["nodes"][nid]["candidates"][ci]
        c["error_head"], c["error_head_source"] = h, "cold_reelaboration"
out = build_out(); out["error_heads"] = f"{len(heads)} cold re-elaborations, {n_workers} workers"
json.dump(out, open(out_p, "w"), ensure_ascii=False, indent=1)
if os.path.exists(out_p + ".partial"): os.remove(out_p + ".partial")
print(json.dumps({"solved": out["solved"], "error_heads": len(err_jobs), "wall_s": out["wall_s"]}), flush=True)
