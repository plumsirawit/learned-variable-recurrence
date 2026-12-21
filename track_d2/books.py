"""Narrow textbook candidates. Check domain, provenance, conflicts and formula cues."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
import gzip
import json
import re

import numpy as np

from .acquire import X
from .bpe import E, evidence, tokenizer
from .corpus import sha, LICENSES, batches
from .frontier import check, digest
from .pack import EOS

RIGHTS = re.compile(
    r"(?i)\b(?:all rights reserved|fair use|no derivatives|noncommercial|sharealike|public domain except|cc[ -]?by[ -]?(?:nc|sa|nd))\b|creativecommons.org/licenses/by-"
)
MATH = re.compile(
    r"(?i)\b(?:algebra|arithmetic|geometry|calculus|derivatives?|equations?|matrix|matrices|statistics|probability|trigonometry|theorem|polynomial|proof|integer|integral)\b"
)


def documents(c):
    recs = [
        m
        for m in map(json.loads, (E / "explanations.jsonl").read_text().splitlines())
        if m["path"].endswith(".gz")
    ]
    for j, rec in enumerate(recs):
        check()
        src = X / rec["source"].split("/")[-1] / rec["path"]
        path = X / "review" / f"{j}.keep"
        if sha(path) != evidence("extend")[j]["sha"] or sha(src) != rec["sha"]:
            raise ValueError("input drift")
        with path.open() as f:
            keep = {int(line.split()[0]): int(line.split()[2]) for line in f}
        with gzip.open(src) as f:
            for i, line in enumerate(f):
                if i not in keep:
                    continue
                row = json.loads(line)
                m = row["metadata"]
                text = row["text"].strip()
                n = keep.pop(i)
                if m["license"] not in LICENSES or not m["url"].startswith(("https://", "http://")):
                    raise ValueError("license")
                if RIGHTS.search(text) or "�" in text or any(len(l) > 8000 for l in text.splitlines()):
                    c["risk"] += 1
                    continue
                domain = " ".join(str(m.get(k, "")) for k in ("url", "subject", "title")).replace(
                    "_", " "
                )
                if (
                    not (
                        MATH.search(domain)
                        or "math.libretexts.org" in domain
                        or "stats.libretexts.org" in domain
                    )
                    or len(MATH.findall(text)) < 8
                    or text.count("=") < 4
                ):
                    c["off_domain"] += 1
                    continue
                c[m["license"].split("/")[-2]] += 1
                yield f"{j}-{i}", text, n
        if keep:
            raise ValueError("missing books")


def main():
    check()
    c = Counter()
    tok = tokenizer()
    idx = X / "books.idx"
    out = X / "books.bin"
    with idx.open("x") as f, out.open("xb") as buf:
        for batch in batches(documents(c), 32):
            for (uid, text, n), result in zip(
                batch, tok.encode_batch_fast([s for _, s, _ in batch]), strict=True
            ):
                if len(result.ids) != n or tok.decode(result.ids) != text:
                    raise ValueError("roundtrip")
                print(uid, c["positions"], n, digest(text), file=f)
                np.asarray([*result.ids, EOS], dtype="<u2").tofile(buf)
                c.update(documents=1, positions=n + 1, content=n)
    print(json.dumps(dict(counts=c, idx=sha(idx), sha=sha(out))))


if __name__ == "__main__":
    main()
