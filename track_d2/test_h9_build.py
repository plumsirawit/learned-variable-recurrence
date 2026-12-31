"""Synthetic checks of the immutable H9 library readback."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import h9_build as h


class Readback(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = h.t.directory(self.root, "Demo")
        files = {"Synthetic.olean": h.t.put(self.folder, "Synthetic.olean", b"fixture")}
        self.entries = {"Demo/Synthetic.lean": {"files": files}}
        stub = patch.object(h, "guard")
        stub.start()
        self.addCleanup(stub.stop)

    def test_clean(self):
        h.verify(self.root, self.entries)

    def test_corrupt(self):
        (self.folder / "Synthetic.olean").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            h.verify(self.root, self.entries)

    def test_extra(self):
        h.t.put(self.folder, "Extra.olean", b"extra")
        with self.assertRaises(ValueError):
            h.verify(self.root, self.entries)

    def test_redirect(self):
        (self.folder / "alias").symlink_to("Synthetic.olean")
        with self.assertRaises(ValueError):
            h.verify(self.root, self.entries)
