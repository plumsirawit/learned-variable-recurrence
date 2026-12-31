"""Closed batch comparison. Private keyed indices only. No scores or model input."""

from collections import Counter, defaultdict
from ctypes import CDLL, POINTER, c_uint32 as Word
from pathlib import Path
import json
import sys

if __package__:
    from .features import h, encode, file_hash, finish
else:
    sys.path.insert(0, "/app")
    from features import h, encode, file_hash, finish


def array(values):
    return (Word * len(values))(*values)


class Index:
    def __init__(self, rows, threshold, lib="/kernel.so"):
        self.lib = CDLL(str(lib))
        self.lib.start_index.argtypes = [Word]
        self.lib.start_index.restype = None
        self.lib.add_row.argtypes = [POINTER(Word), Word]
        self.lib.lookup.argtypes = [
            POINTER(Word),
            Word,
            Word,
            Word,
            POINTER(Word),
            Word,
            POINTER(Word),
            Word,
        ]
        tags = {}
        packed = []
        for group in rows:
            if len(group) != len(set(group)):
                raise ValueError("duplicate")
            packed.append(sorted(tags.setdefault(x, len(tags)) for x in group))
        self.tags = tags
        self.n = len(packed)
        self.threshold = threshold
        self.out = (Word * (2 * self.n))()
        self.lib.start_index(len(tags))
        for vals in packed:
            if self.lib.add_row(array(vals), len(vals)):
                raise ValueError("posting")
        self.sample([])

    def sample(self, indices):
        self.audit = array(indices)

    def query(self, values):
        known = [k for x in values if (k := self.tags.get(x)) is not None]
        n = self.lib.lookup(
            array(known),
            len(known),
            len(values),
            self.threshold,
            self.out,
            self.n,
            self.audit,
            len(self.audit),
        )
        if not 0 <= n <= self.n:
            raise ValueError("index discrepancy")
        return {self.out[2 * i]: self.out[2 * i + 1] for i in range(n)}


def verify(folder, schema, files):
    r = json.loads((folder / "receipt.json").read_bytes())
    if r["schema"] != schema or r["key_id"] != h(Path("/key").read_bytes().hex()):
        raise ValueError("snapshot")
    if any(file_hash(folder / k) != r["files"][k] for k in files):
        raise ValueError("integrity")
    return r


def channel(members, kind, fp, flags, details, sample=None):
    exact = defaultdict(list)
    names = defaultdict(list)
    for i, row in enumerate(members):
        exact[row[kind][0]].append(i)
        if kind == "type":
            for n in row["names"]:
                names[n].append(i)
    index = Index([r[kind][1] for r in members], 70 if kind == "surface" else 75)
    if sample is not None:
        index.sample(sample)
    size = 0
    for line in fp:
        record = json.loads(line)
        key, features = record[-1]
        hits = index.query(features)
        for i in exact.get(key, ()):
            hits[i] = hits.get(i, 0) | 4
        for i in names.get(record[0], ()):
            hits[i] = hits.get(i, 0) | 8
        if sample is not None:
            if hits and not set(hits).isdisjoint(sample):
                raise ValueError("negative drift")
        elif hits:
            for i, bits in sorted(hits.items()):
                flags[i][kind] |= bits
                details.write(encode([kind, i, *record[:-1], bits]) + b"\n")
        size += 1
    return size


def dispositions(rows, flags):
    blocked = set()
    uncertain = set()
    for i, rec in enumerate(rows):
        f = flags[i]
        if f["type"] & 4:
            blocked.add(rec["family"])
        elif any(f.values()):
            uncertain.add(rec["family"])
    return [
        (
            "context"
            if r["role"] == "context_only"
            else (
                "target_overlap"
                if r["family"] in blocked
                else "hold" if r["family"] in uncertain else "screen_negative"
            )
        )
        for r in rows
    ]


def main():
    from external import targets
    root = Path("/index")
    src = Path("/candidates")
    ext = Path("/extra")
    aux = verify(ext, "contest-prefix/2", ["prefixes"])
    bench = verify(root, "answer-free-index/2", ["surface", "types"])
    cand = verify(src, "candidate-index/2", ["members"])
    if (
        any(
            aux["pins"][k] != bench["pins"][k]
            or aux["counts"][k + "_missing"]
            or aux["counts"][k + "_ambiguous"]
            or aux["counts"][k + "_keys"] != bench["counts"][k + "_files"]
            for k in ("mini", "putnam")
        )
        or bench["counts"]["absent_modules"]
    ):
        raise ValueError("incomplete coverage")
    with (src / "members").open("rb") as f:
        rows = list(map(json.loads, f))
    if (
        len(rows) != cand["members"]
        or h([[r["handle"], r["binding"], r["family"], r["role"]] for r in rows]) != cand["binding"]
    ):
        raise ValueError("projection")
    if Path("/input").exists() or Path("/math.git").exists() or Path("/offer").exists():
        raise ValueError("separation")
    rows, policy = targets(cand, rows, h(bench), json.loads(Path("/app/external.json").read_bytes()))
    flags = [Counter() for _ in rows]
    sizes = {}
    with open("referrals", "xb") as details:
        for kind, path in [("surface", "surface"), ("type", "types")]:
            with (root / path).open("rb") as fp:
                sizes[kind] = channel(rows, kind, fp, flags, details)
        with (ext / "prefixes").open("rb") as fp:
            sizes["prefix"] = channel(rows, "surface", fp, flags, details)
        if sizes["prefix"] != sum(aux["counts"][k + "_keys"] for k in ("mini", "putnam")):
            raise ValueError("prefix")
    if sizes["type"] != bench["counts"]["typed"] or sizes["surface"] != sum(
        v for k, v in bench["counts"].items() if k.endswith("_signatures")
    ):
        raise ValueError("truncation")
    actions = dispositions(rows, flags)
    groups = {r["family"] for r, a in zip(rows, actions) if a == "screen_negative"}
    sample = set(sorted(groups, key=lambda x: h(["D2-recurring-2", x]))[:300])
    selected = [i for i, r in enumerate(rows) if r["family"] in sample]
    if sample:
        for kind, path in [("surface", "surface"), ("type", "types")]:
            with (root / path).open("rb") as fp:
                if sizes[kind] != channel(rows, kind, fp, flags, None, selected):
                    raise ValueError("repeat")
        with (ext / "prefixes").open("rb") as fp:
            if sizes["prefix"] != channel(rows, "surface", fp, flags, None, selected):
                raise ValueError("repeat prefix")
    with open("dispositions", "xb") as out:
        for r, a in zip(rows, actions):
            out.write(encode([r["handle"], r["binding"], r["family"], r["role"], a]) + b"\n")
    finish(
        dict(
            schema="screen-result/2",
            **policy,
            candidate=cand["manifest"],
            binding=cand["binding"],
            index=h(bench),
            extra=h(aux),
            objectives={
                k: Counter(a for r, a in zip(rows, actions) if r["role"] == k)
                for k in sorted(set(r["role"] for r in rows))
            },
            input=h(cand),
            counts=Counter(actions),
            negative_families=len(groups),
            audit_families=len(sample),
            audit_members=len(selected),
            audit_digest=h(sorted(sample)),
            manual_pairs=0,
            model_uses=[],
            training_authorization=False,
            scoring=False,
        ),
        ["dispositions", "referrals"],
    )


if __name__ == "__main__":
    main()
