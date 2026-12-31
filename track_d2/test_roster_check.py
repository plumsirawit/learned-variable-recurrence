import json
from hashlib import sha256
import unittest
from .custody.roster_check import verify, rank, split, REV


class RosterTests(unittest.TestCase):
    def test_synthetic_gate(self):
        tree = {f"Mathlib/Fake{i}.lean": f"{i:040x}" for i in range(8743)}
        train = [p for p in tree if split(p) < 90]
        dev = next(p for p in tree if 90 <= split(p) < 95)
        test = next(p for p in tree if split(p) >= 95)
        assigned = set(train[:3760])

        def names(p, n):
            return [[p, tree[p], f"{i:064x}"] for i in range(n)]

        roster = dict(
            revision=REV,
            inventory_job=25320323,
            locked=names(test, 4680),
            unused=names(dev, 516),
            inventory=[[p, tree[p]] for p in sorted(train[3760:5801], key=rank)],
        )

        def check(data, wrong=False):
            raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode() + b"\n"
            return verify(raw, "" if wrong else sha256(raw).hexdigest(), tree, assigned)

        self.assertFalse(check(roster)["narrowed"])
        with self.assertRaises(ValueError):
            check(roster, True)
        for bad in (
            dict(extra=1),
            dict(unused=[]),
            dict(locked=names(dev, 4680)),
            dict(inventory=roster["inventory"][::-1]),
            dict(locked=[roster["locked"][0]] * 4680),
        ):
            with self.assertRaises(ValueError):
                check(dict(roster, **bad))
        assigned.remove(train[0])
        assigned.add(roster["inventory"][-1][0])
        with self.assertRaises(ValueError):
            check(roster)
