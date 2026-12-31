from unittest import TestCase
from . import intake_report as ir


class Intake(TestCase):
    def test_receipt(self):
        data = ir.load(ir.ROOT / "intake.json")
        lineage = ir.load(ir.ROOT / "lineage.json")
        historical = lineage["post_freeze_intake"]
        self.assertEqual(ir.sha(ir.ROOT / "intake.json"), historical["sha256"])
        self.assertEqual(data["snapshot"], historical["base"])
        self.assertEqual(data["pending_pack"], dict(records=144, input=5251, answer=2900))
        self.assertEqual(data["pending_grants"]["records"], 53)
        self.assertEqual(data["added_to_pack"], 0)
        self.assertEqual(len({v["manifest"] for v in data["grants"].values()}), 26)
        self.assertFalse(data["uses"] or data["training"] or data["release"] or data["scoring"])

    def test_grants_and_drafts(self):
        from .scale_store import ROOT

        reports = ROOT.parent / "lvr-track-e/reports/track_e"
        graph = reports / "lineage.json"
        if not (reports / "screening7.json").exists():
            self.skipTest("requires companion E worktree")
        g = ir.load(graph)
        old = ir.load(ir.ROOT / "intake.json")
        totals, pins = ir.paired(
            g, ir.load(reports / "screening6.json"), g["screening6"]["vocab_measurement"]
        )
        self.assertEqual(old["pending_pack"], totals)
        self.assertEqual(old["grants"], pins)
        self.assertEqual(
            old["pending_grants"],
            ir.drafts(g["screening7"], ir.load(reports / "screening7.json"))[0],
        )
        g["revoked"] = [g["source_nestb"]["manifest"]]
        with self.assertRaises(ValueError):
            ir.paired(
                g, ir.load(reports / "screening6.json"), g["screening6"]["vocab_measurement"]
            )
        review = g["screening7"]
        review["draft"]["distlongb"]["admitted"] = 1
        with self.assertRaises(ValueError):
            ir.drafts(review, ir.load(reports / "screening7.json"))
