"""Frozen train-only integration manifest. No reads of unlisted Mathlib files."""
from pathlib import Path
import json
import sys

from prefix import patch, sha, training
from site_guard import patch_safe

CONFIG = Path(__file__).with_name("pilot_files.json")
C08 = "04513b8bd82f35c3fe0e686ea21b0ad38e0dc5c29879c9ea4e0ae53e92cfffd0"


def files(old):
    raw = old.read_text()
    if sha(raw) != C08:
        raise ValueError("unexpected C08 manifest")
    return [row for row in json.loads(raw)[4:] if 20 <= row[1] <= 30][:8]


def select(root, split_of):
    data = json.loads(CONFIG.read_text())
    if len(data) != 8 or len({r[0] for r in data}) != 8:
        raise ValueError("expected eight distinct files")
    manifest = []
    for rel, expected, digest in data:
        if not (rel.startswith("Mathlib/") and ".." not in Path(rel).parts and
                training(rel) and split_of(rel) == "train" and 20 <= expected <= 30):
            raise ValueError("not a dense train file")
        text = (root / rel).read_text()
        if sha(text) != digest or len(patch(text)[1]) != expected:
            raise ValueError(f"wrong Mathlib version or site count for {rel}")
        sites = sorted(patch_safe(text)[1].items())[:16]
        if len(sites) != 16:
            raise ValueError(f"insufficient safe starts in {rel}")
        manifest.extend(dict(file=rel, decl_line=line, decl=name, source=digest)
                        for line, name in sites)
    if sha(json.dumps(manifest, sort_keys=True)) != MANIFEST:
        raise ValueError("declaration manifest drift")
    return manifest


MANIFEST = "a02938969b9bb1ae996d0b296e2a0ddae49446fbe201badce28dedb1d01195e4"

if __name__ == "__main__":
    print(json.dumps(files(Path(sys.argv[1])), indent=2))
