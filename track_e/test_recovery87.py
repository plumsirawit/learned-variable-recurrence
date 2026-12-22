import unittest
from . import build87 as b


class Recovery87Test(unittest.TestCase):
    def test_only_closed_dependencies(self):
        graph = {"verified": set(), "dependent": {"verified"}, "other": set(),
                 "held": {"missing"}, "child": {"held"}, "unsafe": None}
        self.assertEqual(b.needed(graph, ["dependent", "child", "unsafe"]),
                         {"dependent": ["verified"], "verified": []})
        self.assertEqual(b.needed(graph, ["missing"]), {})

    def test_separate_inventory_and_screening(self):
        packets = {b.rec.delivery(i, env)["packet"] for env in (False, True) for i in range(4)}
        self.assertEqual(len(packets), 8)
        self.assertEqual(len(set(b.SELECTED)), 4)
        self.assertEqual(set(b.INDEX), set(b.PREVIOUS))

    def test_receipt_bindings(self):
        from . import prepare87 as prep
        from pathlib import Path
        m = prep.manifest()
        self.assertEqual(m["selected_crosswalks"], list(b.SELECTED))
        self.assertEqual(m["deliveries"], b.rec.REGISTER)
        for filename in ("build87.py", "recovery87.py"):
            self.assertEqual(b.pin(Path(__file__).with_name(filename).read_bytes()), m["software"][filename])
        for project, entry in m["inputs"].items():
            self.assertEqual(entry["plan"]["source"], b.INDEX[project])
            self.assertEqual(b.pin(b.encode(entry["plan"])), entry["plan_sha256"])
            self.assertEqual(entry["plan"]["uses"], [])
