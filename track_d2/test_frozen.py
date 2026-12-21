from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from . import frozen, night, guard, proof_lengths, supply_live, scale_store


class FrozenScope(TestCase):
    def test_work_window_is_separate(self):
        with patch("socket.gethostname", return_value="zahedi"), patch(
            "time.time", return_value=night.END + 1
        ), patch.object(Path, "exists", return_value=False):
            guard.check()
            with self.assertRaises(RuntimeError):
                night.active()
        with patch("socket.gethostname", return_value="zahedi"), patch(
            "time.time", return_value=guard.CUTOFF - 300
        ):
            with self.assertRaises(RuntimeError):
                frozen.guard()

    def test_refuse_other_folders_drift_and_revocation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = root / "a", root / "b"
            for p in [a, b]:
                p.mkdir(mode=0o700)
                (p / "row").write_bytes(b"one")
            with patch.multiple(
                frozen, BASE=a, COPY=b, OUT=root, ROOT=root, Z=root
            ), patch.object(frozen, "active"):
                self.assertTrue(frozen.pair(a))
                with self.assertRaises(ValueError):
                    frozen.pair(b)
                for flag in ("STOP", "REVOKED"):
                    with patch.object(frozen, "COPY", root / ("marker_" + flag)):
                        (root / ("marker_" + flag)).mkdir(mode=0o700)
                        (root / ("marker_" + flag) / flag).touch()
                        with self.assertRaises(RuntimeError):
                            frozen.pair(a)
                (b / "row").write_bytes(b"two")
                with self.assertRaises(ValueError):
                    frozen.pair(a)

    def test_prefix(self):
        from hashlib import sha256
        from .shards import encode

        reg = scale_store.REGISTRY
        n = reg["previous_parents"]
        parents = [
            scale_store.screened_verify.CURRENT,
            *(v["pin"] for v in reg["offers"].values()),
        ]
        self.assertEqual(sha256(encode(parents[:n])).hexdigest(), reg["previous_prefix"])
        self.assertLess(n, len(parents))

    def test_length_boundary_and_receipt(self):
        counts = Counter()
        proof_lengths.account(counts, 260, 4)
        self.assertEqual(counts["over_256"], 0)
        proof_lengths.account(counts, 261, 4)
        self.assertEqual(counts["labels_in_over_256"], 257)
        root = Path(__file__).resolve().parents[1] / "reports/track_d2"
        receipt = supply_live.load(root / "proof_lengths.json")
        self.assertEqual(receipt["snapshot"], supply_live.SNAPSHOT)
        self.assertFalse(receipt["training"] or receipt["scoring"] or receipt["release"])
        groups = receipt["groups"]
        total = groups.pop("all")
        self.assertEqual(Counter(total), sum(map(Counter, groups.values()), Counter()))
        whole = supply_live.load(root / "supply.json")["streams"]["whole"]
        self.assertEqual(total["labels"], whole["labels"])
        self.assertEqual(total["records"], whole["records"])
