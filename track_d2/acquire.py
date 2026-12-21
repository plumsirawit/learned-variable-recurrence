"""Pinned training-only upstream mirrors. Read no remote dataset scripts."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1
import json
import sys
from pathlib import Path
import subprocess

from .frontier import check, W
from .corpus import sha, HERE

X = W / "expansion"


def fetch(spec):
    check()
    repo, rev, rel, n, h = spec
    if "test" in rel.lower() or ".." in rel or Path(rel).is_absolute():
        raise ValueError("training assets only")
    out = X / repo.split("/")[1] / rel
    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not out.exists():
        url = f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{rel}"
        with out.open("xb") as f:
            subprocess.run(
                ["curl", "--max-filesize", str(max(n, 65536)), "-fsSL", "--max-time", "600", url],
                stdout=f,
                check=True,
            )
    actual = sha(out)
    if (
        out.stat().st_size != n
        or (actual if len(h) == 64 else sha1(f"blob {n}\0".encode() + out.read_bytes()).hexdigest()) != h
    ):
        raise ValueError(f"identity drift in {rel}")
    return dict(source=repo, path=rel, bytes=n, sha=actual)


if __name__ == "__main__":
    lock = json.loads(
        (HERE / ("explanations.lock" if sys.argv[1:] == ["more"] else "expansion.lock")).read_text()
    )
    lock = [r for r in lock if r[2] != "4plus/part_000000.parquet"]  # gated, no access
    with ThreadPoolExecutor(5) as pool:
        for row in pool.map(fetch, lock):
            print(json.dumps(row), flush=True)
