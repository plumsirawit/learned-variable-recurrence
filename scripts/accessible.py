#!/usr/bin/env python3
"""Accessible-premise filtering: transitive import closure per module, from /tmp/lvr-spongn/premises/imports.jsonl
(scripts/export_imports.lean). Bitset closures as Python ints. A premise is accessible from file F if its module
is F's own module (declaration order is not checked here) or is in F's import closure."""
import json
import sys
from functools import lru_cache
from pathlib import Path

P = Path("/tmp/lvr-spongn/premises")


class Access:
    def __init__(self, corpus="premises.jsonl"):
        rows = [json.loads(l) for l in open(P / "imports.jsonl")]
        self.idx = {r["module"]: i for i, r in enumerate(rows)}
        self.imp = [[self.idx[m] for m in r["imports"] if m in self.idx] for r in rows]
        sys.setrecursionlimit(100000)
        self._clos = {}
        mods = {d["name"]: d["module"] for d in map(json.loads, open(P / corpus))}
        self.pmod = {n: self.idx.get(m, -1) for n, m in mods.items()}

    def closure(self, i):
        if i in self._clos:
            return self._clos[i]
        stack, order = [i], []
        while stack:                                   # iterative post-order DFS
            j = stack[-1]
            pend = [k for k in self.imp[j] if k not in self._clos and k not in order and k != j]
            if pend:
                stack.extend(pend[:1]); continue
            stack.pop()
            if j in self._clos:
                continue
            b = 1 << j
            for k in self.imp[j]:
                b |= self._clos.get(k, 0)
            self._clos[j] = b
        return self._clos[i]

    def accessible(self, file_rel, name):
        mod = file_rel[:-5].replace("/", ".")
        i = self.idx.get(mod)
        j = self.pmod.get(name, -1)
        if i is None or j < 0:
            return True                                # unknown: do not filter
        return bool((self.closure(i) >> j) & 1)
