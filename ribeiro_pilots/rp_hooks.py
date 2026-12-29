"""Pilot V priority hook (spec V §5), bound to the bundle's search.py (sha256 in spec V Amendment 1).

search.TheoremSearch.run keeps a max-first heap of (-key, counter, node) through the module-global `heapq`:
  * pop:            key = -negcum                                   (cum, including re-expansion penalties)
  * child push:     -(key + l)                                       (l = candidate log-probability)
  * re-expansion:   the popped node is pushed back with -(key - 2.0)
install_value_priority replaces `search.heapq` (for this search only) with a proxy that leaves pops and the
re-expansion push unchanged and rewrites only child pushes to
    key(child) = key(parent) - v(parent) + l + v(child),   v(s) = lam * log max(p(s), 1e-4), v(root) = 0,
i.e. the bundle's cumulative log-probability key (penalties included, as in the bundle) plus the child's OWN value
term, never accumulated down the tree. With lam = 0 every key is bit-identical to the bundle's (no scorer call)."""
import heapq as _hq
import sys


class _ValueHeap:
    def __init__(self, scorer, lam):
        self.scorer, self.lam, self.last = scorer, lam, None
        self.calls = 0

    def heappop(self, h):
        item = _hq.heappop(h)
        self.last = item[2]
        return item

    def heappush(self, h, item):
        negkey, c, node = item
        if node is self.last or "_v" in node:            # re-expansion of the popped node: unchanged
            return _hq.heappush(h, item)
        vp = self.last.get("_v", 0.0) if self.last is not None else 0.0
        v = 0.0
        if self.lam:
            v = self.lam * self.scorer.logv_text(node["goals"]); self.calls += 1
        node["_v"] = v
        return _hq.heappush(h, (negkey + vp - v, c, node))

    def __getattr__(self, name):
        return getattr(_hq, name)


def install_value_priority(ts, scorer, lam):
    mod = sys.modules[type(ts).__module__]
    proxy = _ValueHeap(scorer, lam)
    mod.heapq = proxy
    return proxy


def uninstall(ts):
    sys.modules[type(ts).__module__].heapq = _hq
