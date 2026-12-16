#!/usr/bin/env python3
"""BM25 premise-retrieval baseline (non-neural).

- Corpus: all exported Mathlib theorems; each document = name + pretty-printed type.
- Query: the goal state.
- Tokens: identifier sub-tokens (split at . _ and camelCase, lower-cased) plus single non-ASCII math symbols.
- Metric: recall@k on dev records that have at least one theorem label, i.e. the fraction of labelled premises
  found in the top k, averaged per record (LeanDojo convention). Also R@k-any (any label in the top k).

Usage: premise_bm25.py [n_eval=3000]"""
import gzip
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp

P = Path("/tmp/lvr-spongn/premises"); DS = Path("/tmp/lvr-spongn/mathlib_ds")
TOK = re.compile(r"[A-Za-z][a-z0-9]*|[A-Z]+(?![a-z])|[^\sA-Za-z0-9_.,()\[\]{}:']")


def toks(s):
    return [t.lower() for t in TOK.findall(s)]


def build(names, docs, k1=1.2, b=0.75):
    vocab = {}; rows, cols, vals = [], [], []
    for i, d in enumerate(docs):
        c = {}
        for t in toks(d):
            j = vocab.setdefault(t, len(vocab)); c[j] = c.get(j, 0) + 1
        for j, v in c.items():
            rows.append(i); cols.append(j); vals.append(v)
    tf = sp.csr_matrix((vals, (rows, cols)), shape=(len(docs), len(vocab)), dtype=np.float32)
    dl = np.asarray(tf.sum(1)).ravel(); avg = dl.mean()
    df = np.bincount(tf.indices, minlength=len(vocab))
    idf = np.log(1 + (len(docs) - df + 0.5) / (df + 0.5)).astype(np.float32)
    tf = tf.tocoo()
    w = tf.data * (k1 + 1) / (tf.data + k1 * (1 - b + b * dl[tf.row] / avg)) * idf[tf.col]
    W = sp.csr_matrix((w, (tf.row, tf.col)), shape=tf.shape).T.tocsr()      # terms × docs
    return vocab, W


def main():
    n_eval = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    corpus = sys.argv[2] if len(sys.argv) > 2 else "premises.jsonl"; LS = sys.argv[3] if len(sys.argv) > 3 else "premises"
    C = [json.loads(l) for l in open(P / corpus)]
    C = [d for d in C if d["kind"] == "thm"]
    names = [d["name"] for d in C]; idx = {n: i for i, n in enumerate(names)}
    t0 = time.time()
    vocab, W = build(names, [d["name"] + " " + d["type"] for d in C])
    print(f"corpus {len(C)} thms, vocab {len(vocab)}, build {time.time()-t0:.0f}s", flush=True)
    recs = [json.loads(l) for l in gzip.open(DS / "dev.jsonl.gz", "rt")]
    labs = [json.loads(l) for l in gzip.open(DS / f"dev_{LS}.jsonl.gz", "rt")]
    items = [(r, [idx[n] for n in L["thms"] if n in idx]) for r, L in zip(recs, labs)]
    items = [x for x in items if x[1]]
    rng = np.random.default_rng(0); sel = rng.choice(len(items), min(n_eval, len(items)), replace=False)
    K = (1, 10, 64); rec = {k: [] for k in K}; anyr = {k: [] for k in K}
    for s in sel:
        r, gold = items[s]
        q = {}
        for t in toks(r["goal"]):
            if t in vocab:
                q[vocab[t]] = 1.0
        if not q:
            for k in K:
                rec[k].append(0); anyr[k].append(0)
            continue
        qi = np.array(list(q)); scores = np.asarray(W[qi].sum(0)).ravel()
        top = np.argpartition(-scores, 64)[:64]; top = top[np.argsort(-scores[top])]
        for k in K:
            hit = len(set(gold) & set(top[:k].tolist()))
            rec[k].append(hit / len(gold)); anyr[k].append(hit > 0)
    res = {"n_eval": len(sel), "corpus": len(C),
           **{f"R@{k}": float(np.mean(rec[k])) for k in K}, **{f"Rany@{k}": float(np.mean(anyr[k])) for k in K}}
    print(json.dumps(res))
    (P / ("bm25_dev.json" if LS == "premises" else f"bm25_dev_{LS}.json")).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
