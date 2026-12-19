#!/usr/bin/env python3
"""Build R-tok stage-1 tokenizers from the +auto train strings (goal with retrieved premises, tactic) and report
round-trip exactness, sequence lengths and fallback rates on dev. Output: /tmp/lvr-spongn/rtok/<name>/tok.json."""
import json
import random
import statistics as st
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import train_tacgen as TG  # noqa: E402
from lvr import rtok  # noqa: E402

OUT = Path("/tmp/lvr-spongn/rtok")
PREM = "/tmp/lvr-spongn/mathlib_ds/{split}_ret_v0.jsonl.gz"
tr = TG.load("train", "auto", PREM, 16)
dv = TG.load("dev", "auto", PREM, 16)
random.Random(0).shuffle(dv); dv = dv[:20000]
texts = [g for g, _ in tr] + [t for _, t in tr]
print("train pairs", len(tr), flush=True)
rep = {}
ARMS = {"lex16": lambda: rtok.LexTok.build(texts, n_id=16000),
        "lex4": lambda: rtok.LexTok.build(texts, n_id=4000),
        "seg16": lambda: rtok.LexTok.build(texts, n_id=8000, n_piece=8000, seg=True),
        "seg4": lambda: rtok.LexTok.build(texts, n_id=2000, n_piece=3000, seg=True),
        "bpe16": lambda: rtok.BPETok.build(texts, 16000),
        "bpe4": lambda: rtok.BPETok.build(texts, 4000)}
only = sys.argv[1].split(",") if len(sys.argv) > 1 else list(ARMS)
old = json.loads((OUT / "report.json").read_text()) if (OUT / "report.json").exists() else {}
rep.update(old)
for name, mk in [(n, ARMS[n]) for n in only]:
    t0 = time.time(); tok = mk(); bt = time.time() - t0
    d = OUT / name; d.mkdir(parents=True, exist_ok=True); tok.save(d)
    t0 = time.time()
    exact_t = exact_g = 0; gl, tl, tc = [], [], []; spelled = 0; ntok = 0
    for g, t in dv:
        ei, eg = tok.encode(t), tok.encode(g)
        exact_t += tok.decode(ei) == t; exact_g += tok.decode(eg) == g
        gl.append(len(eg)); tl.append(len(ei)); tc.append(len(t))
        if name.startswith(("lex", "seg")):
            spelled += sum(1 for i in ei if i == tok.vocab["B<"]); ntok += len(ei)
    et = time.time() - t0
    rep[name] = {"vocab": len(tok.vocab), "build_s": round(bt), "enc_dec_ms_per_pair": round(1000 * et / len(dv), 3),
                 "tactic_exact": round(exact_t / len(dv), 4), "goal_exact": round(exact_g / len(dv), 4),
                 "tactic_len_mean": round(st.mean(tl), 2), "tactic_len_p90": sorted(tl)[int(.9 * len(tl))],
                 "goal_len_mean": round(st.mean(gl), 1), "goal_len_p90": sorted(gl)[int(.9 * len(gl))],
                 "goal_gt416": round(sum(x > 416 for x in gl) / len(gl), 3),
                 "chars_per_tactic_token": round(sum(tc) / sum(tl), 2),
                 "spelled_units_per_tactic_token": round(spelled / ntok, 4) if ntok else None}
    print(name, json.dumps(rep[name]), flush=True)
gc = [len(g) for g, _ in dv]
rep["char"] = {"goal_len_mean": round(st.mean(gc), 1), "goal_gt1200": round(sum(x > 1200 for x in gc) / len(gc), 3),
               "tactic_len_mean": round(st.mean(len(t) + 0 for _, t in dv), 2)}
print("char", json.dumps(rep["char"]))
(OUT / "report.json").write_text(json.dumps(rep, indent=1))
