"""Driver wrapper for pilots V and N, built on pe_search.attach_trace (Prover-Euler, public): it wraps the bundle
Driver's navigation calls (initial, tactic, undo, reset, restart) and returns what the original returned, except
for CYC discards (below).

* Trace (pilot V, `trace=True`): every transition (state id, tactic, status, next state id) of EVERY search,
  solved or not (pe_search keeps only closed searches).
* Tree parent map: the first transition that reaches a state defines its parent (first-discovery tree).
* CYC (pilot N, `cyc=True`): on an open result S' of a tactic applied at state n, rp_canon.is_cycle(path root..n, S')
  -> the tactic is DISCARDED: the driver is moved back to n with the original undo(), it is checked that undo()
  returns n's goals (else RuntimeError: the smoke test then fails loudly), and the wrapper returns ERR, the
  bundle's own return value for a failed tactic, so the search treats the discard exactly like a tactic error.
  ERR must be bound to the bundle's error shape before use (spec N Amendment 1; LVR Ribeiro checks search.py).
"""
from rp_canon import is_cycle

ERR = ("E", [])  # what the bundle Driver.tactic returns for an erroring tactic (driver_py._cmd on an "E" line);
# search.py then assumes the driver is already back at the node (no undo), which the discard path guarantees


def attach(d, trace=True, cyc=False):
    T = {"cur": None, "states": {}, "edges": set(), "parent": {}, "cyc_discards": 0, "cyc_root": 0,
         "open_results": 0}

    def sid(goals):
        k = "\x00".join(goals)
        if k not in T["states"]:
            T["states"][k] = len(T["states"])
        return T["states"][k]

    def goals_of(i):
        for k, v in T["states"].items():
            if v == i:
                return k.split("\x00")

    def path_to_root(i):
        out, seen = [], set()
        while i is not None and i not in seen:
            seen.add(i); out.append(goals_of(i)); i = T["parent"].get(i)
        return out[::-1]
    o_init, o_tac, o_undo, o_reset, o_restart = d.initial, d.tactic, d.undo, d.reset, d.restart

    def initial(*a, **k):
        g = o_init(*a, **k); T["cur"] = list(g) if g is not None else None
        if T["cur"] is not None:
            T["root"] = sid(T["cur"])
        return g

    def tactic(text):
        st, g = o_tac(text)
        pre = T["cur"]
        if st == "O" and g is not None:
            T["open_results"] += 1
            if cyc and pre is not None and is_cycle(path_to_root(sid(pre)), list(g)):
                ust, ug = o_undo()
                if ust != "O" or ug is None or list(ug) != pre:
                    raise RuntimeError("CYC: undo() did not return the node state")
                T["cyc_discards"] += 1; T["cyc_root"] += sid(pre) == T.get("root")
                if ERR is None:
                    raise RuntimeError("CYC: rp_trace.ERR not bound (spec N Amendment 1)")
                return ERR
            if pre is not None:
                a, b = sid(pre), sid(list(g))
                if trace:
                    T["edges"].add((a, text, "O", b))
                if b not in T["parent"] and b != a and b != T.get("root"):
                    T["parent"][b] = a
            T["cur"] = list(g)
        elif st == "C":
            if pre is not None and trace:
                T["edges"].add((sid(pre), text, "C", -1))
            T["cur"] = None
        elif st is None:
            T["cur"] = None
        return st, g

    def undo():
        st, g = o_undo(); T["cur"] = list(g) if st == "O" and g is not None else None; return st, g

    def reset():
        st, g = o_reset(); T["cur"] = list(g) if st == "O" and g is not None else None; return st, g

    def restart(*a, **k):
        T["cur"] = None; return o_restart(*a, **k)
    d.initial, d.tactic, d.undo, d.reset, d.restart = initial, tactic, undo, reset, restart
    return T


def export(T):
    return {"states": [k.split("\x00") for k, _ in sorted(T["states"].items(), key=lambda kv: kv[1])],
            "edges": sorted(T["edges"], key=lambda e: (e[0], e[1], e[3]))}
