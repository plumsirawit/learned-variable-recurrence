"""Independent private receipt checks for the data-mixture decision."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
import json
import tarfile

import numpy as np

from .arms import OUT, WIDTH, ROWS
from .bpe import E, evidence
from .corpus import sha
from .history import H
from .frontier import check


def snapshot():
    objects = {
        r["path"]: r["sha"]
        for r in map(json.loads, (E / "acquire.jsonl").read_text().splitlines())
        if r["source"] == "Goedel-LM/Goedel-Pset-v1"
    }
    with tarfile.open(H / "goedel-head.bin") as f:
        for i, m in enumerate(f):
            if i > 10 or m.size > 1000000:
                break
            if m.isfile() and "/environments/" in m.name:
                env = json.load(f.extractfile(m))
                if env.get("resolved"):
                    version = env["toolchain"]
            if m.isfile() and "/snapshots/" in m.name:
                meta = json.load(f.extractfile(m))
                if {r["path"]: r["sha256"] for r in meta["files"]} != {
                    k: v for k, v in objects.items() if k != "LICENSE"
                }:
                    raise ValueError("snapshot drift")
                return dict(
                    source_files=len(meta["files"]), toolchain=version, prefix=sha(H / "goedel-head.bin")
                )
    raise ValueError("snapshot missing")


def verify():
    check()
    result = {}
    assigned = {}
    for k, v in evidence("matched")["arms"].items():
        data = OUT / (k + ".bin")
        if sha(data) != v["sha"] or sha(data.with_suffix(".idx")) != v["idx"]:
            raise ValueError("block receipt")
        assigned[k] = np.memmap(data, mode="r", dtype="<u2").reshape(100 * ROWS, WIDTH + 1)
    for pair, diff in [("AB", 36), ("BC", 20), ("AC", 56)]:
        count = int(np.any(assigned[pair[0]] != assigned[pair[1]], axis=1).sum())
        if count != diff * ROWS:
            raise ValueError("alignment")
        result[pair] = count
    capped = {}
    seen = set()
    for r in map(json.loads, (E / "canonical.jsonl").read_text().splitlines()):
        path = H / (r["file"] + ".labels2")
        if sha(path) != r["index"]:
            raise ValueError("archive label drift")
        c = Counter()
        local = set()
        with path.open() as f:
            for line in f:
                proof, uid, n, m = line.split()
                if uid in local:
                    continue
                local.add(uid)
                c.update(first=1, header=int(n), body=int(m))
                if uid not in seen:
                    seen.add(uid)
                    c.update(marginal=1, net_body=int(m), net_header=int(n))
        capped[r["file"]] = c
    print(json.dumps(dict(different_rows=result, snapshot=snapshot(), one_per_goal=capped)))


if __name__ == "__main__":
    verify()
