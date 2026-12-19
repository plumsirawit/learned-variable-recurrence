"""C21. Inventory remaining sparse files with no overlap with C08/C12/C14/C17/C19."""
import json
from pathlib import Path
import sys
from collections import Counter

from prefix import patch,training,stopped,sha
from rewrite import patch as rewrite_patch


def remaining(root,used):
    raw = (used/"manifest.json").read_text()
    assert sha(raw)=="c89870e322bf2e2d313b2ff941bc896a9a0b2bfd999a9354990a0eec60d440f7"
    old = {r[0] for r in json.loads(raw)}
    candidates = []
    for p in (root/"Mathlib").rglob("*.lean"):
        if stopped():
            raise InterruptedError
        rel = str(p.relative_to(root))
        if not training(rel) or rel in old:
            continue
        text = p.read_text()
        n = len(patch(text)[1])
        if 1<=n<=7 and len(rewrite_patch(text)[1])<3:
            candidates.append([rel,n,sha(text)])
    return sorted(candidates,key=lambda v:sha("C21"+v[0]))


if __name__=="__main__":
    files = remaining(Path(sys.argv[1]),Path(sys.argv[2]))
    print(len(files),sum(r[1] for r in files),Counter(r[1] for r in files))
