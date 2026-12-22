import json
import unittest

from . import foundation_build as b, foundation_check as f
from .digest_offer import pin, encode


class Foundation(unittest.TestCase):
    def test_import_boundary(self):
        header = "module\npublic import Foundation.Test\n"
        self.assertEqual(b.imports(header), {"Foundation/Test.lean"})
        for extra in ("macro_rules", "elab", "syntax", "axiom", "unsafe", "run_meta",
                      "import Batteries.Tactic.OpenPrivate", "import Unknown.Library"):
            self.assertIsNone(b.imports(header + extra + "\n"))

    def test_native_receipts_are_not_grants(self):
        raw = (b.f.e.REPORTS / "foundation80.json").read_bytes()
        self.assertEqual(pin(raw), "8dd92d07e5202f338a87dbf1d4290cc321b2a18ba95e0698d780703da05b5c5f")
        obj = json.loads(raw)
        self.assertEqual(obj["deliveries"], b.f.TRANSPORT)
        self.assertEqual(pin(encode(obj["build"])), f.BUILD)
        self.assertEqual(obj["build"]["matched"], 30)
        self.assertEqual(set(obj["lanes"]), {"a", "b", "owner"})
        for lane, entry in obj["lanes"].items():
            report = entry["report"]
            self.assertEqual(report["lane"], lane)
            self.assertEqual(pin(encode(report)), entry["pin"])
            self.assertEqual(report["passed"], 33)
            self.assertEqual(report["build"], f.BUILD)
            self.assertFalse(report["uses"] or report["admitted"])
        self.assertFalse(obj["training_authorization"] or obj["release"] or obj["admitted"])
