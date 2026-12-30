#!/usr/bin/env python3
"""Learning pilot 1 §13 (exploratory ALL-0.3U control), written 30 Dec ~18:55 CET while the §13 search was running,
before any of its counts were looked at. Re-uses lp_pilot1_analyze.py's definitions (loaded by exec of its function
block) with the same coverage assertion, solved = verified, exact McNemar, exact conditional 95% CI, 231-file bootstrap.
Contrasts (exploratory, no verdict language): ATOM-4p - ALL-0.3U (view at matched updates/schedule),
ALL-0.3U - ALL (training length, same view), plus the same lines on the 687 prefix-state keys.
Output: aggregates only (JSON on stdout)."""
import json, sys
from pathlib import Path
src = (Path(__file__).resolve().parent / "lp_pilot1_analyze.py").read_text()
src = src.split("ARMS = {")[0]                        # definitions only (load, ver, binom_p, cp, contrast, panel lists)
sys.argv = [sys.argv[0], "--atomm-ok"]; ns = {"__file__": __file__}; exec(src, ns)
ARMS = {"ALL": "lp1_all_s{}", "ATOM-4p": "lp1_atom4p_s{}", "ALL-0.3U": "lp1_all03_s{}"}
R = {a: {s: ns["load"](t.format(s)) for s in (1, 2)} for a, t in ARMS.items()}
keys = sorted(ns["PANEL"]); kp = sorted(ns["PANEL"] - ns["FALLB"]); ver = ns["ver"]
res = {"runs": {f"ALL-0.3U_s{s}": {"search_solved": sum(x["solved"] for x in R["ALL-0.3U"][s].values()),
                                   "verified": sum(ver(x) for x in R["ALL-0.3U"][s].values()),
                                   "anytime_verified": {B: sum(ver(x, B) for x in R["ALL-0.3U"][s].values()) for B in (4, 8, 16, 32)},
                                   "clock_cut": sum((not x["solved"]) and x["s"] >= 0.98 * 600 and x["stats"].get("run", 0) < 160
                                                    for x in R["ALL-0.3U"][s].values())} for s in (1, 2)}}
for name, a, b in (("ATOM-4p_vs_ALL-0.3U", "ATOM-4p", "ALL-0.3U"), ("ALL-0.3U_vs_ALL", "ALL-0.3U", "ALL")):
    res[name] = ns["contrast"](R[a], R[b], keys); res[name + "_prefix687"] = ns["contrast"](R[a], R[b], kp)
print(json.dumps(res, indent=1))
