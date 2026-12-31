"""Count original proof fields after screening. Do not infer human authorship from validity."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
import io
import json
import re

from .history import H
from .bpe import E
from .corpus import sha
from .frontier import check


def classify(rec, archive):
    import pyarrow.parquet as pq
    name = rec["file"]
    path = H / (name + ".labels2")
    idx = H / (name + ".idx")
    if (
        archive["file"] != name
        or sha(idx) != archive["index"]
        or sha(path) != rec["index"]
        or sha(H / name) != archive["sha"]
    ):
        raise ValueError("drift")
    with idx.open() as f:
        _, off, n = next(json.loads(l) for l in f if '/corpus/canonical/proofs.parquet"' in l)
    with (H / name).open("rb") as f:
        f.seek(off)
        table = pq.ParquetFile(io.BytesIO(f.read(n))).read(
            columns=["id", "source_refs", "verification_status"]
        )
    roles = {}
    for r in table.to_pylist():
        if r["verification_status"] != "valid":
            continue
        fields = set()
        for ref in r["source_refs"]:
            m = re.search(r"field=([a-z_]+)", ref["location"])
            fields.add(m[1] if m else "unknown")
        roles[r["id"]] = "+".join(sorted(fields))
    counts = Counter()
    with path.open() as f:
        for line in f:
            proof, _, _, m = line.split()
            group = roles[proof]
            counts[group] += 1
            counts[group + "_tokens"] += int(m)
    return counts


if __name__ == "__main__":
    check()
    pairs = zip(
        *[
            map(json.loads, (E / (k + ".jsonl")).read_text().splitlines())
            for k in ["canonical", "history"]
        ],
        strict=True
    )
    print(json.dumps({r["file"]: classify(r, a) for r, a in pairs}))
