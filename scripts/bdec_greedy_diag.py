#!/usr/bin/env python3
"""Diagnostic (declared 28 Dec after P1, not a re-test of the frozen criterion): does the batched path reproduce the
reference GREEDY row? For each sel_panel2 root goal, greedy decode (k = 1) with (a) the reference m4_search
Policy.sample path on GPU bf16 and (b) the batched Engine (128 rows, 16 concurrent requests). Compare strings."""
import json, sys
from pathlib import Path
import torch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import m4_search as M, batched_decode as BD, train_tacgen as TG

run = "/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s1"
goals = [json.loads(l)["goal"] for l in open("/tmp/lvr-spongn/runs_b2/extract_main/sel_panel2.jsonl")]
pol = M.Policy(run, "cuda")
ref = []
for g in goals:
    out = pol.sample(g, 1, 1.0)
    ref.append(out[0][0] if out else None)
eng = BD.Engine(pol.m, torch.device("cuda"), rows=128, maxt=160)
inv = pol.inv; bat = [None] * len(goals); nxt = 0
while nxt < len(goals) or eng.active():
    while nxt < len(goals) and len(eng.free) >= 1 and len(eng.reqs) < 16:
        eng.add(nxt, TG.encode(goals[nxt], "", pol.vocab)[0][:-1], 1, 1.0, 160, nxt); nxt += 1
    for rid, rows, lps, _ in eng.step():
        r = rows[0]; bat[rid] = "".join(inv.get(i, "?") for i in r[:r.index(TG.EOS)]) if TG.EOS in r else None
same = sum(a == b for a, b in zip(ref, bat))
if len(sys.argv) > 1:   # 28 Dec 23:00: optional private per-goal dump for the mismatch breakdown
    json.dump([{"i": i, "ref": a, "bat": b} for i, (a, b) in enumerate(zip(ref, bat))], open(sys.argv[1], "w"))
print(json.dumps({"goals": len(goals), "greedy_identical": same, "rate": round(same / len(goals), 3),
                  "ref_none": sum(a is None for a in ref), "bat_none": sum(b is None for b in bat)}))
