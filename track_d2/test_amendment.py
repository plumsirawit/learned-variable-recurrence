import unittest
import json
from pathlib import Path
from .release import HISTORICAL_HOLDS, WITHDRAWN, LEGACY_SFT
from .screen_fixture import rehearsal, Index, Mock


class Amendment(unittest.TestCase):
    def test_dispositions(self):
        root = Path(__file__).resolve().parents[1] / "reports/track_d2"
        j = json.loads((root / "lineage.json").read_bytes())
        r = json.loads((root / "night/reassessment.json").read_bytes())
        v = json.loads((root / "night/candidate5.json").read_bytes())
        for k, item in r["results"].items():
            if k not in ("2", "3"):
                continue
            row = j["datasets"]["direct_v" + k]
            self.assertIn(item["vocabulary"], HISTORICAL_HOLDS)
            self.assertNotIn(item["vocabulary"], WITHDRAWN)
            self.assertEqual(row["assessment"], "GREEN")
            self.assertFalse(row["training_authorization"] or row["full_pack_portable"])
            self.assertEqual(sum(item["portable"].values()), item["verified"]["whole"])
        self.assertEqual(len(LEGACY_SFT), 2)
        self.assertEqual(v["tokenizer"], j["datasets"]["direct_v3"]["tokenizer"])
        self.assertEqual(v["checks"]["verified"]["whole"] + v["excluded"]["sft_type_repeat"], 14836)
        self.assertEqual(v["parents"] + sum(v["excluded"].values()), 54755)
        self.assertFalse(
            v["training_authorization"] or v["release_approved"] or v["track_e_included"]
        )
        self.assertEqual(
            j["datasets"]["e_logic"]["pins"]["manifest"],
            j["datasets"]["e_logic_v3"]["pins"]["manifest"],
        )
        self.assertEqual(j["weights"]["demo29"]["weight_rights"], "PENDING")

    def test_screen(self):
        result = rehearsal()
        self.assertEqual(sum(result["decisions"].values()), 12)
        self.assertEqual(result["protected_inputs"], 0)
        self.assertFalse(result["authorized_uses"])
        for invalid in ([], [Mock("True", "mock-a", "", "mock-family")]):
            with self.assertRaises(ValueError):
                Index(invalid)

    def test_supplement(self):
        root = Path(__file__).resolve().parents[1] / "reports/track_d2"
        index = json.loads((root / "lineage.json").read_bytes())["datasets"]
        joint = json.loads((root / "night/joint.json").read_bytes())
        ext = json.loads((root / "night/extension5.json").read_bytes())
        v5 = json.loads((root / "night/candidate5.json").read_bytes())
        self.assertEqual(index["extension_v5"]["manifest"], joint["extension"])
        self.assertEqual(joint["extension"], ext["manifest"])
        self.assertEqual(joint["base"], ext["parent"])
        self.assertEqual(ext["parent"], v5["manifest"])
        self.assertEqual(ext["tokenizer"], v5["tokenizer"])
        self.assertFalse(joint["merged"] or joint["track_e_included"])
        self.assertFalse(ext["excluded"])
        for obj in [ext, joint, index["extension_v5"]]:
            self.assertFalse(obj["training_authorization"] or obj["release_approved"])
        t = joint["inventory"]
        self.assertEqual(t["content"], ext["dense"] + v5["dense"])
        self.assertEqual(t["parents"], ext["parents"] + v5["parents"])
        self.assertEqual(t["theorem_types"], t["source"] + t["whole"])
        self.assertEqual(t["parents"], t["theorem_types"] + t["definition"])
        for k in ("source", "whole", "definition", "segment", "labels"):
            self.assertEqual(t[k], ext["verified"][k] + v5["checks"]["verified"][k])
        self.assertEqual(
            t["labels"], sum(t[k] for k in ("whole", "whole_answer", "segment", "segment_answer"))
        )
        self.assertEqual(
            divmod(t["positions"] - 1, 98304),
            (joint["hypothetical_full_steps"], joint["hypothetical_tail"]),
        )
