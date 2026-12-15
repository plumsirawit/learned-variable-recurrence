#!/usr/bin/env python3
"""Q3a teacher-forced oracle-premise diagnostic (plan_review3.md).

On dev records whose tactic names ≥1 labelled theorem (seed-0 sample), score the target tactic under three
contexts:
- none: goal only;
- retrieved: goal ⊣ top-16 retrieved names, as in v1 training;
- oracle: goal ⊣ gold names, then retrieved names to fill 16, shuffled (seed 0).
Disclosure: oracle uses labels from the human proof; diagnostic upper bound only.

Metrics per context:
- nll/char over the whole tactic;
- nll/char over the characters of premise-name mentions inside the tactic (the identifier as written);
- greedy exact match (EM);
- whether the greedy tactic contains ≥1 gold name as an identifier.

Usage: diag_oracle_premises.py '{"runs": ["tg_atomic_v1", "tg_atomic_v1np", "tg_auto_v1"], "n": 2000}'"""
import gzip
import json
import random
import re
import sys
from pathlib import Path

SPEC = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("{") else {}
sys.path.insert(0, str(Path(__file__).resolve().parent))
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
import train_tacgen as TG  # noqa: E402

DS = Path("/tmp/lvr-spongn/mathlib_ds"); ROOT = Path("/tmp/lvr-spongn/runs_m4")


def mention_spans(tac, gold):
    spans = []
    for n in gold:
        parts = n.split(".")
        for i in range(len(parts)):                       # longest written suffix of the full name
            s = ".".join(parts[i:])
            for m in re.finditer(r"(?<![\w.'])" + re.escape(s) + r"(?![\w'])", tac):
                spans.append((m.start(), m.end()))
            if spans:
                break
    return spans


def main():
    sp = SPEC; n = sp.get("n", 2000); dev = torch.device("cuda")
    recs = [json.loads(l) for l in gzip.open(DS / "dev.jsonl.gz", "rt")]
    labs = [json.loads(l) for l in gzip.open(DS / "dev_premises.jsonl.gz", "rt")]
    rets = [json.loads(l) for l in gzip.open(DS / "dev_ret_v0.jsonl.gz", "rt")]
    items = [(r, L["thms"], R) for r, L, R in zip(recs, labs, rets)
             if L["thms"] and r["tactic"].strip() and len(r["tactic"]) <= TG.TAC_MAX]
    random.Random(0).shuffle(items)
    out = {}
    for run in sp.get("runs", ["tg_atomic_v1", "tg_atomic_v1np", "tg_auto_v1"]):
        rsp = json.loads((ROOT / run / "result.json").read_text())["spec"]
        track = rsp["track"]
        its = [x for x in items if track == "auto" or (x[0]["cls"] == "atomic" and TG.strict_atomic(x[0]["tactic"]))][:n]
        TG.GOAL_MAX = rsp.get("goal_max", 768)
        vocab = json.loads((ROOT / run / "vocab.json").read_text()); inv = {i: c for c, i in vocab.items()}
        m = TG.TacGen(len(vocab) + 4, d=rsp.get("d", 320), L=rsp.get("L", 4), h=rsp.get("h", 8),
                      ffn=rsp.get("ffn", 1280), maxlen=TG.GOAL_MAX + TG.TAC_MAX + 2).to(dev)
        m.load_state_dict(torch.load(ROOT / run / "weights.pt", map_location=dev)); m.eval()
        k = rsp.get("prem_k", 16)
        res = {}
        for ctx in ("none", "retrieved", "oracle"):
            rng = random.Random(0)
            tot = tok = ptot = ptok = em = gold_used = 0
            goals = []
            for r, gold, ret in its:
                if ctx == "none":
                    names = None
                elif ctx == "retrieved":
                    names = ret[:k]
                else:
                    names = list(dict.fromkeys(gold + [x for x in ret if x not in gold]))[:k]; rng.shuffle(names)
                goals.append(TG.with_premises(r["goal"], names))
            with torch.no_grad():
                for i in range(0, len(its), 32):
                    batch = [(TG.encode(g, its[i + j][0]["tactic"].strip(), vocab), its[i + j])
                             for j, g in enumerate(goals[i:i + 32])]
                    L = max(len(s) for (s, _), _ in batch)
                    ids = torch.tensor([s + [TG.PAD] * (L - len(s)) for (s, _), _ in batch], device=dev)
                    with torch.autocast("cuda", dtype=torch.bfloat16):
                        lp = torch.log_softmax(m(ids[:, :-1]).float(), -1)
                    nll = -lp.gather(2, ids[:, 1:, None])[..., 0]
                    for b, ((s, start), (r, gold, _)) in enumerate(batch):
                        tac = r["tactic"].strip()
                        span = nll[b, start - 1:start - 1 + len(tac)]   # positions predicting tactic chars
                        tot += span.sum().item(); tok += len(tac)
                        for a, e in mention_spans(tac, gold):
                            ptot += span[a:e].sum().item(); ptok += e - a
                    outs = TG.greedy_batch(m, goals[i:i + 32], vocab, inv, dev)
                    for o, (r, gold, _) in zip(outs, its[i:i + 32]):
                        em += o.strip() == r["tactic"].strip()
                        gold_used += bool(mention_spans(o, gold))
            res[ctx] = {"nll_char": tot / tok, "nll_premise_char": ptot / max(1, ptok), "em": em / len(its),
                        "greedy_uses_gold": gold_used / len(its), "n": len(its)}
            print(run, ctx, res[ctx], flush=True)
        out[run] = res
    (ROOT / "diag_oracle_premises.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
