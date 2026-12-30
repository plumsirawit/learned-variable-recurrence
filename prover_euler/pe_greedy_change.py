"""First-step greedy proposal change (Ribeiro EI review, director 30 Dec), CPU only, from D3 outputs already held.
The D3 decoder's row 0 is the search's greedy row (argmax every token, 192-token cap); its text on each fixed
diagnostic state (d3_train 2,000 states, d3_post 644) is the model's first greedy proposal. Count states whose
whitespace-normalised greedy text differs from the parent's. Aggregates only.
Usage: pe_greedy_change.py PROG=SCOREDIR [...]   (e.g. c1=.../d2/scores_a c1b=.../c1b/diag/scores)"""
import json, os, sys
P4 = ("d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run")
LAB = ("r1_student", "r1_control", "r2_student", "r2_control")
norm = lambda t: " ".join(t.split())
def g0(sd, s, lab, P):
    return [norm(json.loads(l)["texts"][0]) for l in open(os.path.join(sd, f"{s}__{lab}__{P}.jsonl"), encoding="utf-8")]
out = {}; dirs = dict(a.split("=", 1) for a in sys.argv[1:])
for prog, sd in dirs.items():
    for s in ("d3_train", "d3_post"):
        res = {}
        for P in P4:
            par = g0(sd, s, "parent", P); row = {"states": len(par)}
            for lab in LAB:
                x = g0(sd, s, lab, P); row[lab] = sum(a != b for a, b in zip(par, x))
            row["r2_student_vs_r2_control"] = sum(a != b for a, b in zip(g0(sd, s, "r2_student", P), g0(sd, s, "r2_control", P)))
            res[P] = row
        res["pooled"] = {k: sum(res[P][k] for P in P4) for k in ["states", *LAB, "r2_student_vs_r2_control"]}
        out.setdefault(prog, {})[s] = res
if len(dirs) >= 2:      # reproducibility: the same parent decoded in two separate jobs
    a, b = list(dirs.values())[:2]
    out["parent_repro_changed"] = {s: sum(sum(x != y for x, y in zip(g0(a, s, "parent", P), g0(b, s, "parent", P))) for P in P4)
                                   for s in ("d3_train", "d3_post")}
print(json.dumps(out, indent=1))
