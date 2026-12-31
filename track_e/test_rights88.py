import json
from pathlib import Path
import unittest

from . import rights88 as r, replay88


class Dependencies(unittest.TestCase):
    def setUp(self):
        self.row = dict(root_grant=r.link.GEOMETRY_LICENSE, root_notice=r.link.GEOMETRY_NOTICE,
                        provenance=False, status="candidate", uses=[], notice_sha256=None,
                        header_review="missing_or_ambiguous_notice",
                        signals=dict(protected_signal=False, restriction=False,
                                     root_candidate=True, unsafe=False))

    def test_notice_boundaries(self):
        text = ("/- Copyright A. All rights reserved.\nAuthors: A\n" + r.APACHE + "\n-/").encode()
        self.row.update(provenance=True, header_review="permissive_candidate", notice_sha256=r.pin(text))
        self.assertEqual(r.attribution(text, self.row), ("explicit", text))
        for restriction in (b"All rights reserved.", b"Non-commercial", b"NO-AI", b"no derivatives"):
            self.assertEqual(r.attribution(text+b"\n"+restriction, self.row)[0], "hold")
        with self.assertRaises(ValueError):
            r.attribution(text.replace(b"Copyright A", b"Copyright B"), self.row)

    def test_root_only_and_supplement(self):
        self.assertEqual(r.attribution(b"module", self.row), ("inherited", None))
        header = ("/- " + r.APACHE + " -/").encode()
        self.assertEqual(r.attribution(header, self.row), ("supplement", header))
        self.assertEqual(r.attribution(b"All rights reserved.", self.row)[0], "hold")
        self.row["uses"] = ["proof_supervision"]
        with self.assertRaises(ValueError):
            r.attribution(b"module", self.row)

    def test_review_is_not_admission(self):
        raw = (r.b.rec.ROOT / "rights88.json").read_bytes()
        self.assertEqual(r.pin(raw), replay88.RIGHTS)
        doc = json.loads(raw)
        self.assertEqual(doc["reviewer"], r.pin(Path(r.__file__).read_bytes()))
        self.assertEqual((doc["uses"], doc["admitted"]), ([], 0))
        self.assertEqual(sum(doc["source_review"].values()), 3520)
        self.assertEqual(sum(doc["local_review"].values()), 1084)
        self.assertEqual({s[2] for s in replay88.link.SCOPES}, set(range(103,107)))
