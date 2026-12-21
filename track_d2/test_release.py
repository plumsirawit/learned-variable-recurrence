"""Policy checks on synthetic lineage and public receipts only."""

import unittest
from .release import stamp, authorize, classify, verify_checkpoint
from .release_audit import assessment
from .f2_data import evidence, REPORT
import json
from .guard import require_gpu_admission
from .f2_bpe import retired
from .e_stage import PIN


class Release(unittest.TestCase):
    def setUp(self):
        self.g = {}
        self.src = self.add(
            "source",
            [],
            license="Apache-2.0",
            reviewed=True,
            objection=False,
            revision="r",
            attribution="attribution",
            notice="grant",
            modifications="sliced",
        )
        self.tok = self.add("tokenizer", [self.src])
        self.sup = self.add("pack", [self.src, self.tok], uses=["supervision"])
        self.image = dict(
            kind="checkpoint",
            sha256="a" * 64,
            processing_software="b" * 64,
            training_software="c" * 64,
            tokenizer=self.tok,
            inputs=[dict(use="supervision", root=self.sup)],
            parent=None,
            initialization="random",
            data_review="GREEN",
            weight_rights="PENDING",
            release_approved=False,
        )

    def add(self, kind, parents, **kwargs):
        obj = dict(
            kind=kind,
            sha256=stamp(kind),
            parents=parents,
            status="GREEN",
            uses=kwargs.pop("uses", ["tokenizer", "pretraining", "supervision"]),
            **kwargs
        )
        self.g[stamp(obj)] = obj
        return stamp(obj)

    def test_use_and_revocation(self):
        self.assertEqual(authorize(self.g, self.sup, "supervision"), set(self.g))
        for u in ["pretraining", "tokenizer", "retrieval", "distillation"]:
            with self.assertRaises(ValueError):
                authorize(self.g, self.sup, u)
        for bad in (self.src, self.tok, self.g[self.src]["sha256"]):
            with self.assertRaises(ValueError):
                authorize(self.g, self.sup, "supervision", {bad})
        self.g[self.src]["notice"] = ""
        with self.assertRaises(ValueError):
            authorize(self.g, self.sup, "supervision")

    def test_precedence(self):
        for lic in (
            "CC0-1.0",
            "verified-public-domain",
            "MIT",
            "BSD-3-Clause",
            "CC-BY-4.0",
            "Apache-2.0",
        ):
            self.assertEqual(classify(lic, reviewed=True), "GREEN")
            self.assertEqual(classify(lic, reviewed=True, objection=True), "RED")
            self.assertNotEqual(classify(lic), "GREEN")
        for lic in ("GPL", "LGPL", "AGPL", "MPL", "CC-BY-SA-4.0", "standard-arxiv", "custom"):
            self.assertEqual(classify(lic, reviewed=True), "YELLOW")
        for lic in (
            None,
            "NONE",
            "CC-BY-NC-4.0",
            "CC-BY-ND-4.0",
            "no-AI",
            "proprietary-unauthorized",
        ):
            self.assertEqual(classify(lic, reviewed=True), "RED")
        self.assertEqual(assessment("no-AI")[0], "RED")
        self.assertEqual(assessment("module")[0], "YELLOW")

    def test_image_links(self):
        a = stamp(self.image)
        b = dict(self.image, parent=a, initialization="resume", sha256="d" * 64)
        images = {a: self.image, stamp(b): b}
        self.assertEqual(verify_checkpoint(images, stamp(b), self.g), set(images))
        for bad in [self.src, a]:
            with self.assertRaises(ValueError):
                verify_checkpoint(images, stamp(b), self.g, {bad})
        del images[a]
        with self.assertRaises(ValueError):
            verify_checkpoint(images, stamp(b), self.g)

    def test_teacher_and_legacy(self):
        k = self.add("supervision", [self.src], teacher="t", teacher_terms="missing revision")
        with self.assertRaises(ValueError):
            authorize(self.g, k, "supervision")
        for fn in (retired, require_gpu_admission):
            with self.assertRaises(RuntimeError):
                fn()

    def test_snapshot(self):
        green, old, staged = map(evidence, ("green", "rights", "staged"))
        self.assertEqual(green["vocab"], 8192)
        self.assertEqual(max(green["controls"].values()), green["vocab"] - 1)
        self.assertEqual(sum(old["files"].values()), 2900)
        self.assertEqual(len(old["checkpoints"]), 4)
        self.assertEqual(green["tokenizer"], staged["tokenizer"])
        self.assertNotEqual(evidence("packed")["tokenizer"], green["tokenizer"])
        self.assertNotEqual(staged["pins"], PIN)
        current = json.loads((REPORT.parent / "night/staged3.json").read_bytes())
        self.assertEqual(current["pins"], PIN)
        self.assertNotEqual(staged["tokenizer"], current["tokenizer"])
        self.assertFalse(staged["trained"])
        self.assertEqual(staged["uses"], ["supervision"])
