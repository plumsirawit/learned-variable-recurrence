from unittest import TestCase
from . import corrections as c
from .digest_offer import encode, pin


class CorrectionTests(TestCase):
    def setUp(self):
        self.batch = "example"
        self.file = dict(path="screen.jsonl.gz", bytes=1, sha256=pin(b"a"))
        self.common = dict(
            batch_id=self.batch,
            uses=[],
            schema="zahedi-screen/2",
            files=[self.file],
            screening_only=True,
            marker=0,
        )
        self.old = encode(dict(self.common, training_autparation=False))
        self.new = dict(self.common, training_authorization=False)
        self.meta = dict(
            manifest=pin(self.old), file=self.file["sha256"], bytes=len(self.old) + 1
        )

    def test_exact_producer_correction(self):
        raw = encode(self.new)
        self.assertEqual(c.compare(self.old, raw, self.batch, self.meta, pin(raw)), self.file)
        with self.assertRaises(ValueError):
            c.compare(self.old, raw, self.batch, self.meta, pin(self.old))

    def test_no_cross_batch_or_role_change(self):
        for change in [
            dict(batch_id="other"),
            dict(uses=["source_lm"]),
            dict(training_authorization=True),
            dict(training_authorization=0),
            dict(training_autparation=False),
            dict(marker=False),
            dict(files=[dict(self.file, path="../x")]),
        ]:
            raw = encode(dict(self.new, **change))
            with self.assertRaises(ValueError):
                c.compare(self.old, raw, self.batch, self.meta, pin(raw))

    def test_all_headers_before_staging_and_restart(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from . import transport as t

        with TemporaryDirectory() as tmp:
            source, staged, target = (
                t.directory(Path(tmp), name) for name in ("old", "delivery", "new")
            )
            pins = {}
            prior = dict(
                uses=[],
                training_authorization=False,
                release=False,
                screened=0,
                admitted=0,
                files={},
            )
            for i in range(7):
                batch = f"test-{i}"
                file = dict(self.file)
                common = dict(self.common, batch_id=batch, files=[file])
                if not i:
                    file["path"] = "crosswalk18.json.xz"
                    common["schema"] = "track-e/evidence-1"
                old = encode(dict(common, training_autparation=False))
                new = encode(dict(common, training_authorization=False))
                parent = t.directory(source, batch)
                t.put(parent, "manifest.json", old)
                t.put(parent, file["path"], b"a")
                pins[batch] = t.put(t.directory(staged, batch), "manifest.json", new)
                prior["files"][batch] = dict(
                    manifest=pin(old), file=pin(b"a"), bytes=len(old) + 1
                )
            with self.assertRaises(ValueError):
                c.recover(
                    source,
                    staged,
                    target,
                    prior,
                    dict(pins, **{"test-6": "0" * 64}),
                    lambda: None,
                )
            self.assertFalse(list(target.iterdir()))
            result = c.recover(source, staged, target, prior, pins, lambda: None)
            self.assertEqual(result, c.recover(source, staged, target, prior, pins, lambda: None))
            self.assertEqual(result["admitted"], 0)
            self.assertEqual(t.read(source / batch, "manifest.json"), old)
            self.assertEqual(t.read(target / batch, "manifest.json"), new)
