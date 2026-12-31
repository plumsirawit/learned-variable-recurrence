"""Training-depth ablation analysis (spec section 4-5, director amendments A1-A6). Aggregates only.
Per arm and seed: NLL at r = rbar, best NLL over the r sweep and its argmin, the argmin's inference FLOP multiple
(2 + 2r) / 8 relative to r = 3, relative step at the largest r, greedy agreement rbar vs 2 rbar, best intermediate
NLL at rbar (A1), GPU model, GPU-h and wall (A6), s/step and training tokens/s (real tokens; 64 random rows per step).
Then the three spec readouts, stated before data.
  PD_DS=... PD_RUNS=... python tda_analyze.py WORK_DIR LOG_DIR OUT_JSON
"""
import glob, json, os, re, statistics, subprocess, sys
from pathlib import Path

W, LOGS, OUT = sys.argv[1:4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_tacgen as TG  # noqa: E402
TG.DS = Path(os.environ["PD_DS"])

ARMS = {  # name: (family, rbar or None for dense, steps)
    "P1": ("P", 1, 30000), "P2": ("P", 2, 30000), "R3": ("P", 3, 30000), "P6": ("P", 6, 30000), "P12": ("P", 12, 30000),
    "P32": ("P", 32, 30000), "F1": ("F", 1, 59663), "F2": ("F", 2, 40087), "F6": ("F", 6, 17067), "F12": ("F", 12, 9179),
    "F32": ("F", 32, 3616), "D4_30k": ("D", None, 30000), "D8_30k": ("D", None, 30000), "D4_60k": ("D", None, 60000)}
tr = TG.load("train", "auto")
mean_len = statistics.fmean(min(len(g), 1200) + len(t) + 2 for g, t in tr)


def sacct(jid):
    o = subprocess.run(["sacct", "-j", jid, "-X", "-n", "-P", "-o", "ElapsedRaw,State"], capture_output=True, text=True).stdout
    f = o.strip().split("\n")[0].split("|") if o.strip() else ["0", "?"]
    return int(f[0] or 0), f[1]


rows = []
for arm, (fam, rb, steps) in ARMS.items():
    for seed in (1, 2):
        name = f"tda_{arm}_s{seed}"
        names = [name, name + "_lrhalf"]
        dj = [p for n in names for p in [os.path.join(W, f"tda_depth_{n}.json")] if os.path.exists(p)]
        if not dj:
            rows.append({"arm": arm, "seed": seed, "status": "not_run"}); continue
        run = Path(dj[-1]).name[len("tda_depth_"):-5]
        d = json.load(open(dj[-1])); nb = {int(k) if k != "dense" else k: v for k, v in d["nll_by_r"].items()}
        logs = [p for p in glob.glob(os.path.join(LOGS, f"tda_{arm}_s{seed}_*.log")) if "ARM_DONE" in open(p).read()]
        jid = re.search(r"_(\d+)\.log$", logs[-1]).group(1) if logs else None
        txt = open(logs[-1]).read() if logs else ""
        dev = (re.search(r"DEVICE (.+?) job=", txt) or [None, "?"])[1]
        el, st = sacct(jid) if jid else (0, "?")
        ck = [json.loads(l) for l in open(os.path.join(os.environ["PD_RUNS"], run, "ckpt_log.jsonl"))]
        s_train = ck[-1]["s"]; sps = s_train / steps
        r = {"arm": arm, "family": fam, "seed": seed, "run": run, "lrhalf": run.endswith("_lrhalf"),
             "a2_stops": sum(bool(c.get("a2_stop")) for c in ck), "gpu": dev, "job_state": st,
             "gpu_h": round(el / 3600, 3), "wall_h": round(el / 3600, 3), "s_per_step": round(sps, 4),
             "train_tokens_per_s": round(64 * mean_len / sps), "best_intermediate_nll_rbar": min(c["nll_rbar"] for c in ck),
             "best_intermediate_step": min(ck, key=lambda c: c["nll_rbar"])["step"]}
        if rb is None:
            r.update(rbar=None, nll_rbar=nb["dense"], best_nll=nb["dense"], argmin_r=None, flop_mult=None)
        else:
            br = min((k for k in nb if k != "dense"), key=lambda k: nb[k])
            g = json.load(open(os.path.join(W, f"tda_greedy_{run}.json")))
            r.update(rbar=rb, nll_rbar=nb[rb], best_nll=nb[br], argmin_r=br, flop_mult=round((2 + 2 * br) / 8, 3),
                     nll_by_r={str(k): round(v, 5) for k, v in sorted(nb.items())},
                     rel_step_maxr=d["diag_maxr"]["rel_step"][-1], greedy_agree_rbar_2rbar=g["agree"],
                     greedy_em=g["greedy_em"], gamma_absmean=d.get("gamma_absmean"))
        rows.append(r)

ok = [r for r in rows if r.get("status") != "not_run"]
get = lambda a, s: next((r for r in ok if r["arm"] == a and r["seed"] == s), None)
R3 = {s: get("R3", s)["best_nll"] for s in (1, 2)}
dense_ref = {s: min(get("D8_30k", s)["best_nll"], get("D4_60k", s)["best_nll"]) for s in (1, 2)}
iso_param = {a: {s: (get(a, s) is not None and get(a, s)["best_nll"] < R3[s] - 0.005 and get(a, s)["argmin_r"] >= 4)
                 for s in (1, 2)} for a in ("P6", "P12", "P32")}
iso_flop = {a: {s: (get(a, s) is not None and get(a, s)["best_nll"] < min(R3[s], dense_ref[s]) - 0.005
                    and get(a, s)["argmin_r"] >= 4) for s in (1, 2)} for a in ("F6", "F12", "F32")}
shallow = {a: {s: (get(a, s) is not None and abs(get(a, s)["best_nll"] - R3[s]) <= 0.002) for s in (1, 2)}
           for a in ("P1", "P2", "F1", "F2")}
read = {"R3_best": R3, "dense_isoflop_ref_best": dense_ref,
        "iso_param_per_arm": iso_param, "helps_iso_param": any(all(v.values()) for v in iso_param.values()),
        "iso_flop_per_arm": iso_flop, "helps_iso_flop": any(all(v.values()) for v in iso_flop.values()),
        "shallow_per_arm": shallow, "shallow_is_enough": any(all(v.values()) for v in shallow.values()),
        "note": "both-seed rules: P32 has seed 1 only (seed 2 dropped by the cap rule), so it cannot pass them"}
res = {"mean_row_tokens": round(mean_len, 2), "rows": rows, "readouts": read}
json.dump(res, open(OUT, "w"), indent=1)
print("MEAN_ROW_TOKENS", round(mean_len, 2))
for r in ok:
    print(f'{r["arm"]:7s} s{r["seed"]} {r["gpu"][:18]:18s} nll@rbar {r["nll_rbar"]:.4f} best {r["best_nll"]:.4f} '
          f'argmin {r["argmin_r"]} xF {r["flop_mult"]} agree {r.get("greedy_agree_rbar_2rbar")} rel {r.get("rel_step_maxr") and round(r["rel_step_maxr"], 4)} '
          f'bestint {r["best_intermediate_nll_rbar"]:.4f}@{r["best_intermediate_step"]} gpu_h {r["gpu_h"]} s/st {r["s_per_step"]} tok/s {r["train_tokens_per_s"]} a2 {r["a2_stops"]}')
for r in rows:
    if r.get("status") == "not_run": print("NOT_RUN", r["arm"], r["seed"])
print("READOUTS", json.dumps(read))
