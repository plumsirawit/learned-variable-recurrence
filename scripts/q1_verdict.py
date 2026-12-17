"""Q1 frozen verdict (hypothesis A), dev only.

Criterion (q1_protocol.md): "optimisation, not architecture" if some ~5M recipe is >= GR-2M (stage 1c, lr 3e-4)
on dev at n >= 7 in >= 2/3 seeds with 0/3 plateaus. n >= 7 score = mean final dev solve over n7d4, n7d6, n8d4,
n8d6, n10d4 (the same cells Q1c uses). Plateau = final dev n6d4 solve < 50%.
Test numbers are deliberately not read here: they are reported after Q1c's dev-only selection has run.
"""
import json, os, sys

RUNS = "/tmp/lvr-spongn/runs_prover"
SEEDS = (17, 18, 19)
SEL = ("n7d4", "n7d6", "n8d4", "n8d6", "n10d4")
REF = "s1c_GR2M"
RECIPES = ["s1c_GR5M", "q1_lr_GR5M_5e-05", "q1_lr_GR5M_0.0001", "q1_lr_GR5M_0.0002", "q1_lr_GR5M_0.0005",
           "q1_long_GR5M", "q1_deep_GR10b", "q1b_mup_GR5M", "q1b_grow_GRdeep"]
CONTROLS = ["q1_long_GR2M", "q1b_mup_GR2M", "q1b_cont_GR2M"]
PAIRS = [("q1_long_GR5M", "q1_long_GR2M"), ("q1b_grow_GRdeep", "q1b_cont_GR2M")]


def final_dev(name):
    p = os.path.join(RUNS, name, "log.jsonl")
    rows = [json.loads(l) for l in open(p)]
    rows = [r for r in rows if any(k.endswith("n6d4_solve") for k in r)]
    d = rows[-1]
    get = lambda c: [v for k, v in d.items() if k.endswith(c + "_solve") and not k.startswith("test")][0]
    return d.get("step"), {c: get(c) for c in ("n6d4",) + SEL}


def score(dev):
    return 100 * sum(dev[c] for c in SEL) / len(SEL)


def main():
    tab = {}
    for fam in [REF] + RECIPES + CONTROLS:
        tab[fam] = {}
        for s in SEEDS:
            step, dev = final_dev(f"{fam}_s{s}")
            tab[fam][s] = dict(step=step, n7plus=round(score(dev), 1), n6d4=round(100 * dev["n6d4"], 1),
                               plateau=dev["n6d4"] < 0.5)
    out = ["| run | " + " | ".join(f"s{s} n≥7 (n6d4)" for s in SEEDS) + " | mean n≥7 | plateaus | ≥ GR2M seeds | passes |",
           "|---|" + "---|" * (len(SEEDS) + 4)]
    verdict = {}
    for fam in [REF] + RECIPES + CONTROLS:
        r = tab[fam]
        cells = " | ".join(f"{r[s]['n7plus']} ({r[s]['n6d4']:.0f}){'*' if r[s]['plateau'] else ''}" for s in SEEDS)
        mean = sum(r[s]["n7plus"] for s in SEEDS) / len(SEEDS)
        npl = sum(r[s]["plateau"] for s in SEEDS)
        wins = sum(r[s]["n7plus"] >= tab[REF][s]["n7plus"] for s in SEEDS)
        ok = fam in RECIPES and wins >= 2 and npl == 0
        if fam in RECIPES:
            verdict[fam] = dict(wins=wins, plateaus=npl, passes=ok)
        out.append(f"| {fam} | {cells} | {mean:.1f} | {npl}/3 | {wins if fam != REF else '-'}/3 | "
                   f"{'yes' if ok else ('no' if fam in RECIPES else '-')} |")
    out.append("")
    out.append("Paired comparisons (n≥7 dev, per seed):")
    for a, b in PAIRS:
        d = [tab[a][s]["n7plus"] - tab[b][s]["n7plus"] for s in SEEDS]
        out.append(f"- {a} − {b}: " + ", ".join(f"s{s} {x:+.1f}" for s, x in zip(SEEDS, d))
                   + f"; mean {sum(d)/3:+.1f}")
    passing = [f for f, v in verdict.items() if v["passes"]]
    out.append("")
    out.append("**Verdict (A):** " + ("optimisation, not architecture — passing recipes: " + ", ".join(passing)
                                      if passing else "criterion not met by any ~5M recipe"))
    txt = "\n".join(out)
    print(txt)
    json.dump(dict(table=tab, verdict=verdict, passing=passing), open("/tmp/lvr-spongn/q1c/q1_verdict.json", "w"), indent=1)



def test_table():
    """Test n>=7 per run (released after Q1c's dev-only selection, 17 Dec)."""
    out = ["| run | s17 | s18 | s19 | mean |", "|---|---|---|---|---|"]
    for fam in [REF] + RECIPES + CONTROLS:
        v = []
        for s in SEEDS:
            t = json.load(open(os.path.join(RUNS, f"{fam}_s{s}", "result.json")))["test"]
            v.append(100 * sum(t[f"test_{c}_solve"] for c in SEL) / len(SEL))
        out.append(f"| {fam} | " + " | ".join(f"{x:.1f}" for x in v) + f" | {sum(v)/3:.1f} |")
    print("\n".join(out))


if __name__ == "__main__":
    test_table() if "--test" in sys.argv else main()
