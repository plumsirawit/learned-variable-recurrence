import json
from pathlib import Path
import tempfile
import unittest
from .native87_status import n, summary


class Coverage(unittest.TestCase):
    def test_incomplete_then_complete_and_changed_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = dict(project="fixture", token="abc", planned=1, selected=2, supported=1)
            (root / ("a" * 64 + ".json")).write_text("{}")
            self.assertEqual(summary(root, plan, "fixture")["reports"], [])
            inv = root / "inventory.json"
            inv.write_text('{"unit":1}')
            holds = root / "holds"
            holds.write_text("{}")
            h = n.sha(holds)
            holds.rename(root / ("holds-" + h + ".json"))
            report = root / "progress"
            report.write_text(json.dumps(dict(**plan, finished=True, verified=n.sha(inv), holds=h,
                                              matched=1, reused=0, failures={}, admitted=0, uses=[])))
            k = n.sha(report)
            report.rename(root / ("progress-" + k + ".json"))
            (root / ("coverage-" + k + ".json")).write_text(json.dumps(dict(
                selected=2, covered=1, finished=True, plan="fixture", report=k, admitted=0, uses=[])))
            self.assertEqual(summary(root, plan, "fixture")["reports"][0]["covered"], 1)
            with self.assertRaises(ValueError):
                summary(root, plan, "other")
            inv.write_text("{}")
            with self.assertRaises(ValueError):
                summary(root, plan, "fixture")
