from unittest import TestCase
from . import intake_report as ir


class Intake(TestCase):
    def test_receipt(self):
        data = ir.load(ir.ROOT / "intake.json")
        base = ir.load(ir.ROOT / "supply.json")
        self.assertEqual(data["snapshot"], base["snapshot"])
        self.assertEqual(data["pending_pack"], base["screened"]["draft_only"])
        self.assertEqual(data["pending_grants"]["records"], 53)
        self.assertEqual(data["added_to_pack"], 0)
        self.assertEqual(len({v["manifest"] for v in data["grants"].values()}), 26)
        self.assertFalse(data["uses"] or data["training"] or data["release"] or data["scoring"])

    def test_grants_and_drafts(self):
        from .scale_store import ROOT

        reports = ROOT.parent / "lvr-track-e/reports/track_e"
        graph = reports / "lineage.json"
        if not graph.exists() or ir.sha(graph) != ir.GRAPH:
            self.skipTest("requires pinned companion E revision")
        self.assertEqual(ir.report(reports), ir.load(ir.ROOT / "intake.json"))
        g = ir.load(graph)
        g["revoked"] = [g["source_nestb"]["manifest"]]
        with self.assertRaises(ValueError):
            ir.paired(g, ir.load(reports / "screening6.json"), g["screening6"]["vocab_measurement"])
        review = g["screening7"]
        review["draft"]["distlongb"]["admitted"] = 1
        with self.assertRaises(ValueError):
            ir.drafts(review, ir.load(reports / "screening7.json"))
