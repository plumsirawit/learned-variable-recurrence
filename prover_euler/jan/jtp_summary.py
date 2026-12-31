"""Steady-state throughput summary of runner logs (records with step > skip). Usage: jtp_summary.py RUNS_DIR NAME... [--skip 20]"""
import json, os, sys
args = sys.argv[1:]; skip = 20
if "--skip" in args:
    i = args.index("--skip"); skip = int(args[i + 1]); del args[i:i + 2]
R, names = args[0], args[1:]
print("run".ljust(22), "world params_M  sup_ch/s   tok/s   ms/step   MFU   peakGiB pad  mbs/step  status")
for n in names:
    p = os.path.join(R, n, "log.jsonl")
    if not os.path.exists(p):
        print(n.ljust(22), "no log"); continue
    recs = [json.loads(l) for l in open(p)]
    st = next((r for r in recs if r.get("event") == "start"), {})
    xs = [r for r in recs if "loss_char" in r and r["step"] > skip]
    done = any(r.get("event") == "done" for r in recs)
    if not xs:
        print(n.ljust(22), "no steady records", "done" if done else ""); continue
    f = lambda k: sum(r[k] for r in xs) / len(xs)
    print(n.ljust(22), str(st.get("world")).rjust(5), f"{st.get('params', 0)/1e6:8.1f}", f"{f('sup_chars_s'):9.0f}", f"{f('tok_s'):8.0f}",
          f"{f('ms_step'):8.0f}", f"{f('mfu'):6.3f}", f"{max(r['peak_gib'] for r in xs):7.2f}", f"{f('pad_frac'):5.3f}", f"{f('mbs_per_step'):6.1f}",
          "done" if done else "INCOMPLETE")
