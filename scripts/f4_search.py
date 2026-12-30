#!/usr/bin/env python3
"""F4 value-guided search (followons/F4_v64_value_pilot_spec.md §5, addendum 1 item 5). Same arguments as m4_search.py
plus spec key "value_beta" (default 0). m4_search.py itself is NOT modified (pending jobs import it).

  - Policy: run dirs whose result.json spec has "v64" load the extended model (f4_v64.build); others as m4_search.
  - search(): the exact source of m4_search.search, edited in three places so that the heap key is
        key(child) = key(parent popped) + LV(parent) - logp(tactic) - LV(child),   LV(s) = beta * log max(V(s), 1e-3)
    i.e. children inherit the parent's accumulated cost (incl. S3 re-expansion penalties) WITHOUT its value term.
    With beta = 0, LV = 0.0 and V is never computed: the search is identical to m4_search (parity check, f4_parity.sh).
  f4_search.py '<spec json>'"""
import inspect
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m4_search as M  # noqa: E402  (reads SPEC from sys.argv[1] like m4_search)

_src = inspect.getsource(M.search)
_edits = [
    ("    pq = [(0.0, 0, ps0, goal0, [])]\n",
     "    LV = {0: _lv(pol, goal0, sp)}\n    pq = [(0.0 - LV[0], 0, ps0, goal0, [])]\n"),
    ("heapq.heappush(pq, (negl - l, ctr, r[\"proofState\"], g, tr + [tac])); ep[ctr] = R.n_restarts",
     "LV[ctr] = _lv(pol, g, sp); heapq.heappush(pq, (negl + LV[nid] - l - LV[ctr], ctr, r[\"proofState\"], g, tr + [tac])); ep[ctr] = R.n_restarts"),
    ("\"cum\": -(negl - l),", "\"cum\": -(negl + LV[nid] - l), \"lv\": LV[ctr],"),
]
for a, b in _edits:
    assert _src.count(a) == 1, f"m4_search.search changed; edit not unique: {a[:60]}"
    _src = _src.replace(a, b)


def _lv(pol, goal, sp):
    beta = sp.get("value_beta", 0.0)
    if not beta:
        return 0.0
    return beta * math.log(max(pol.value(goal), 1e-3))


M._lv = _lv
exec(compile(_src, M.__file__ + ":search(f4)", "exec"), M.__dict__)   # replaces M.search, used by M.main

_BasePolicy = M.Policy


class V64Policy(_BasePolicy):
    def __init__(self, run, device="cuda", r_test=None):
        sp = json.loads((Path(run) / "result.json").read_text())["spec"]
        if not sp.get("v64"):
            return _BasePolicy.__init__(self, run, device, r_test)
        import torch
        import f4_v64 as V
        self.V, self.torch, self.TG = V, torch, V.TG
        self.vocab = json.loads((Path(run) / "vocab.json").read_text()); self.tok = None
        self.inv = {i: ch for ch, i in self.vocab.items()}
        self.dev = torch.device(device)
        self.goal_max = sp.get("goal_max", V.TG.GOAL_MAX)
        self.ret, self.prem_k, self.ctx, self.ptr = None, 16, (None, None), False
        self.m = V.build(sp, self.vocab, self.dev)
        self.m.load_state_dict(torch.load(Path(run) / "weights.pt", map_location=self.dev)); self.m.eval()
        if r_test and self.m.loop:
            self.m.r_eval = int(r_test)

    def value(self, goal):
        self.TG.GOAL_MAX = self.goal_max
        return self.V.values(self.m, [goal], self.vocab, self.dev)[0]


M.Policy = V64Policy

if __name__ == "__main__":
    M.main()
