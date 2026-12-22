import json
import unittest

from . import alpha_build84 as build, alpha_definitions84 as defs, definitions83, definitions84
from . import paired84, replay84
from .digest_offer import pin


class IntakeChecks(unittest.TestCase):
    def test_import_scope(self):
        code = "module\npublic import Foundation.Logic\nimport AlphaCentauri.Basic\n"
        parent = {"Foundation/Logic.lean"}
        self.assertIsNone(build.imports(code, set()))
        self.assertEqual(build.imports(code, parent), {"AlphaCentauri/Basic.lean"})
        for extra in ("macro_rules", "unsafe", "import Other.Other", "run_elab", "import Mathlib.OpenPrivate"):
            self.assertIsNone(build.imports(code + extra, parent))

    def test_replacement(self):
        self.assertEqual(definitions83.GRANT, definitions84.GRANT)
        self.assertEqual(definitions83.RETURN, definitions84.RETURN)
        self.assertNotEqual(definitions83.PACKET, definitions84.PACKET)
        self.assertNotEqual(definitions83.MANIFEST, definitions84.MANIFEST)

    def test_return(self):
        root = defs.a.f.e.REPORTS
        doc = json.loads((root / "alpha84.json").read_bytes())
        self.assertEqual(doc["transport"], defs.PACKET)
        self.assertEqual(doc["manifests"], list(defs.offer()))
        self.assertEqual(doc["returns"]["alpha"]["positive"], 2)
        self.assertFalse(doc["uses"] or doc["training_authorization"] or doc["admitted"])
        self.assertEqual(doc["readback"], build.READBACK)
        self.assertEqual(paired84.RESEARCH[3], pin((root / "screening31.json").read_bytes()))
        self.assertEqual(len(replay84.BUILD), 64)
