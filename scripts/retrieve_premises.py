#!/usr/bin/env python3
"""Retrieved-premise lists for every Mathlib record, plus a Retriever class used at search time.

For each record of {train,dev,test}.jsonl.gz, the top-K theorem names from a trained dual encoder
(scripts/train_retriever.py) are written to /tmp/lvr-spongn/mathlib_ds/{split}_<ret>.jsonl.gz, one JSON list per
line, aligned with the records. The declaration being proved is excluded (same module and name), so the policy
never sees its own theorem as a premise.

Usage: retrieve_premises.py ret_v0 [K=32]"""
import gzip
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_retriever as TR  # noqa: E402

P = Path("/tmp/lvr-spongn/premises"); DS = Path("/tmp/lvr-spongn/mathlib_ds")


class Retriever:
    def __init__(self, run, device="cuda"):
        run = P / run if not str(run).startswith("/") else Path(run)
        sp = json.loads((run / "result.json").read_text())["spec"]
        self.vocab = json.loads((run / "vocab.json").read_text())
        self.dev = torch.device(device)
        self.m = TR.Enc(len(self.vocab) + 4, d=sp.get("d", 256), L=sp.get("L", 4), h=sp.get("h", 8),
                        ffn=sp.get("ffn", 1024)).to(self.dev)
        self.m.load_state_dict(torch.load(run / "weights.pt", map_location=self.dev)); self.m.eval()
        self.E = torch.load(run / "corpus_emb.pt").to(self.dev).float()
        self.names = json.loads((run / "corpus_names.json").read_text())
        mods = {d["name"]: d["module"] for d in map(json.loads, open(P / "premises.jsonl"))}
        self.mod = [mods.get(n, "") for n in self.names]

    def topk(self, goals, k=32, files=None, decls=None):
        """Top-k names per goal; drops the declaration itself when files and decls are given."""
        with torch.no_grad(), torch.autocast(self.dev.type, dtype=torch.bfloat16):
            Q = self.m(TR.pad([TR.enc_text(g, self.vocab, TR.GOAL, TR.GMAX, True) for g in goals]).to(self.dev)).float()
        idx = (Q @ self.E.T).topk(k + 4, dim=1).indices.cpu().tolist()
        out = []
        for j, row in enumerate(idx):
            names = []
            for i in row:
                n = self.names[i]
                if files and decls and decls[j]:
                    mod = files[j][:-5].replace("/", ".")
                    if self.mod[i] == mod and (n == decls[j] or n.endswith("." + decls[j])):
                        continue
                names.append(n)
            out.append(names[:k])
        return out


def main():
    ret = sys.argv[1]; K = int(sys.argv[2]) if len(sys.argv) > 2 else 32
    R = Retriever(ret)
    for split in ("dev", "test", "train"):
        recs = [json.loads(l) for l in gzip.open(DS / f"{split}.jsonl.gz", "rt")]
        with gzip.open(DS / f"{split}_{ret}.jsonl.gz", "wt") as f:
            for i in range(0, len(recs), 512):
                ch = recs[i:i + 512]
                for names in R.topk([r["goal"] for r in ch], K, [r["file"] for r in ch], [r["decl"] for r in ch]):
                    f.write(json.dumps(names) + "\n")
        print(split, len(recs), flush=True)


if __name__ == "__main__":
    main()
