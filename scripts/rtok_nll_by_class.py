#!/usr/bin/env python3
"""R-tok diagnostic: split a TacGen run's dev tactic NLL by lexical class (lvr/leanlex) of the characters.

The dev sample is the one train_tacgen.py uses for dev_nll_char (seed 7, 2000 examples). Each token's NLL is spread
uniformly over the characters it decodes to; a token that decodes to no characters (spacing flip, partial UTF-8 byte)
carries its NLL forward to the next token. The EOS NLL is its own class. Classes: leanlex kinds, with identifiers
split into ID_ctx (the identifier string occurs in the goal+premise context) and ID_new.
Output: nats per character for each class, the class share of characters, and the class share of total NLL.

usage: CUDA_VISIBLE_DEVICES="" python scripts/rtok_nll_by_class.py RUN_DIR [RUN_DIR ...] > out.json"""
import collections
import json
import random
import sys
from pathlib import Path

_ATT = "--attach" in sys.argv
sys.argv, RUNS = sys.argv[:1], [a for a in sys.argv[1:] if a != "--attach"]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
import train_tacgen as TG  # noqa: E402
from lvr import leanlex, rtok  # noqa: E402

torch.set_num_threads(32)


ATTACH = _ATT      # --attach: whitespace takes the class of the following lexeme (subword tokens carry spaces)


def char_classes(goal, tac):
    cls, pend = [], 0
    for kind, text in leanlex.lex(tac):
        if kind == "ID":
            kind = "ID_ctx" if text in goal else "ID_new"
        if ATTACH and kind in ("SP", "NL"):
            pend += len(text); continue
        cls += [kind] * (pend + len(text)); pend = 0
    return cls + ["SP"] * pend


def main():
    res = {}
    dv_cache = {}
    for run in RUNS:
        run = Path(run); sp = json.loads((run / "result.json").read_text())["spec"]
        key = (sp["track"], sp.get("premises"), sp.get("prem_k", 16))
        if key not in dv_cache:
            dv = TG.load("dev", sp["track"], premises=sp.get("premises"), k=sp.get("prem_k", 16))
            dv_cache[key] = random.Random(7).sample(dv, min(2000, len(dv)))
        dsub = dv_cache[key]
        TG.GOAL_MAX = sp.get("goal_max", 768)
        TG.TOK = rtok.load(str(run)) if sp.get("tok") else None
        vocab = json.loads((run / "vocab.json").read_text())
        inv = {i: ch for ch, i in vocab.items()}
        m = TG.TacGen(len(vocab) + 4, d=sp.get("d", 320), L=sp.get("L", 4), h=sp.get("h", 8), ffn=sp.get("ffn", 1280))
        m.load_state_dict(torch.load(run / "weights.pt", map_location="cpu")); m.eval()
        nll = collections.Counter(); nch = collections.Counter(); tot = 0.0; chars = 0
        for i in range(0, len(dsub), 32):
            batch = dsub[i:i + 32]
            exs = [TG.encode(g, t, vocab) for g, t in batch]
            ids, tgt = TG.batchify(exs, "cpu")
            with torch.no_grad():
                lp = F.cross_entropy(m(ids).float().transpose(1, 2), tgt, ignore_index=-100, reduction="none")
            for b, ((g, t), (s, p)) in enumerate(zip(batch, exs)):
                tok_ids = s[p:-1]; tok_nll = lp[b, p - 1:len(s) - 1].tolist()
                cls = char_classes(g, t); pos = 0; carry = 0.0
                for j, tid in enumerate(tok_ids):
                    if TG.TOK is not None:
                        span = len(TG.TOK.decode(tok_ids[:j + 1])) - len(TG.TOK.decode(tok_ids[:j]))
                    else:
                        span = 1
                    x = tok_nll[j] + carry
                    if span <= 0:
                        carry = x; continue
                    carry = 0.0
                    for c in cls[pos:pos + span] or ["OVER"]:
                        nll[c] += x / max(1, len(cls[pos:pos + span]))
                    for c in cls[pos:pos + span]:
                        nch[c] += 1
                    pos += span
                nll["EOS"] += tok_nll[-1] + carry; nch["EOS"] += 1
                tot += sum(tok_nll); chars += len(t) + 1
        T = sum(nll.values())
        res[run.name] = {"nll_char": round(tot / chars, 4),
                         "by_class": {c: {"nats_per_char": round(nll[c] / max(nch[c], 1), 4),
                                          "char_share": round(nch[c] / max(sum(nch.values()), 1), 4),
                                          "nll_share": round(nll[c] / T, 4)}
                                      for c in sorted(nll, key=lambda c: -nll[c])}}
        print(run.name, res[run.name]["nll_char"], file=sys.stderr, flush=True)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
