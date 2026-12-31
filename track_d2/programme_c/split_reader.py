"""Draft paired A input adapter. Validate a private copy in full or return nothing."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import zip_longest
import json
import os
from pathlib import Path
import re
import stat

from ..f2_data import formal, goal
from .full_tree import BASE
from .search_format import GOAL_SEP
from . import sampler

SCHEMA = "programme-a/train-projection-v1"
FILES = ("pairs.jsonl", "evidence.jsonl")
HASH = re.compile("[a-f0-9]{64}")


def need(ok, stage):
    if not ok:
        raise ValueError("training split mismatch: " + stage)


def identity(g, t):
    return sha256(
        json.dumps([g, t], separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()


def parse(raw):
    def unique(fields):
        need(len(dict(fields)) == len(fields), "repeated field")
        return dict(fields)

    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    need(type(obj) is dict, "object")
    return obj


def lines(root, name, pin, check):
    need(isinstance(pin, str) and HASH.fullmatch(pin), "file pin")
    h = sha256()
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root)
    with os.fdopen(fd, "rb") as stream:
        meta = os.fstat(fd)
        need(
            stat.S_ISREG(meta.st_mode)
            and meta.st_uid == os.getuid()
            and meta.st_mode & 0o077 == 0
            and 0 < meta.st_size <= 2**30,
            "private input",
        )
        n = 0
        while raw := stream.readline(1 << 20):
            if n % 1024 == 0:
                check()
            need(raw.endswith(b"\n") and not raw.endswith(b"\r\n"), "JSONL framing")
            h.update(raw)
            yield parse(raw)
            n += 1
        need(h.hexdigest() == pin, "payload digest")


@dataclass(frozen=True)
class Readback:
    manifest: str
    pairs: tuple
    classes: tuple
    families: int
    declarations: int


def read(folder: Path, approved_manifest: str, *, check):
    """The caller supplies the independent, accepted training manifest pin and stop guard."""
    check()
    need(folder.is_absolute() and folder.resolve() == folder, "copy location")
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        meta = os.fstat(fd)
        need(meta.st_uid == os.getuid() and meta.st_mode & 0o077 == 0, "private copy")
        need(set(os.listdir(fd)) == {"manifest.json", *FILES}, "inventory")
        docs = lines(fd, "manifest.json", approved_manifest, check)
        m = next(docs, None)
        need(m and next(docs, None) is None, "manifest")
        need(
            set(m)
            == set(
                "schema split mathlib goal_sep max_tactic_chars recipe files count classes eligibility".split()
            ),
            "manifest fields",
        )
        need(
            m["schema"] == SCHEMA
            and m["split"] == "train"
            and m["mathlib"] == BASE
            and m["goal_sep"] == GOAL_SEP
            and type(m["max_tactic_chars"]) is int
            and m["max_tactic_chars"] == 192,
            "protocol",
        )
        need(
            m["eligibility"] == "GREEN-F2-human-eval-v2"
            and isinstance(m["recipe"], str)
            and HASH.fullmatch(m["recipe"]),
            "ancestry",
        )
        need(
            type(m["count"]) is int
            and m["count"] > 0
            and type(m["files"]) is dict
            and set(m["files"]) == set(FILES),
            "shards",
        )
        need(
            type(m["classes"]) is dict
            and set(m["classes"]) == set("ABC")
            and all(type(n) is int and n >= 0 for n in m["classes"].values()),
            "classes",
        )
        pairs = []
        labels = []
        ids = set()
        families = {}
        streams = [lines(fd, name, m["files"][name], check) for name in FILES]
        for row, ev in zip_longest(*streams):
            need(
                row
                and ev
                and set(row) == {"id", "goal", "tactic"}
                and set(ev)
                == set("id class declaration file family evidence chrono".split()),
                "aligned evidence",
            )
            g, t = row["goal"], row["tactic"]
            need(
                isinstance(g, str)
                and isinstance(t, str)
                and goal(g)
                and "\n\n" not in g
                and len(t) <= 192
                and formal(t)
                and t == t.strip(),
                "formal surface",
            )
            key = identity(g, t)
            need(
                row["id"] == ev["id"] == key and key not in ids, "identity or duplicate"
            )
            need(
                ev["class"] in ("A", "B", "C") and ev["chrono"] == "at-or-before-pin",
                "class or chronology",
            )
            need(
                all(
                    isinstance(ev[k], str) and HASH.fullmatch(ev[k])
                    for k in ("declaration", "file", "family", "evidence")
                ),
                "reference",
            )
            for ref in (("decl", ev["declaration"]), ("goal", g)):
                need(
                    families.setdefault(ref, ev["family"]) == ev["family"],
                    "inconsistent family",
                )
            ids.add(key)
            pairs.append((g, t))
            labels.append(ev["class"])
        need(
            len(pairs) == m["count"] and Counter(labels) == Counter(m["classes"]),
            "denominator",
        )
        check()
        return Readback(
            approved_manifest,
            tuple(pairs),
            tuple(labels),
            len(set(families.values())),
            sum(k[0] == "decl" for k in families),
        )
    finally:
        os.close(fd)


def character_plan(snapshot, *, check):
    """Training-only Science character map and aggregate preflight. Never write the snapshot."""
    freq = Counter()
    for i, (g, t) in enumerate(snapshot.pairs):
        if i % 1024 == 0:
            check()
        freq.update(g)
        freq.update(t)
    vocab = {
        c: i + 4 for i, c in enumerate(sorted(c for c, n in freq.items() if n >= 20))
    }
    counts = Counter()
    for i, (g, t) in enumerate(snapshot.pairs):
        if i % 1024 == 0:
            check()
        counts.update(
            goal_chars=len(g),
            tactic_chars=len(t),
            eos=1,
            labels=len(t) + 1,
            utf8=len((g + t).encode()),
            truncated=int(len(g) > 1200),
            removed=max(0, len(g) - 1200),
            unknown_goal=sum(c not in vocab for c in g[-1200:]),
            unknown_tactic=sum(c not in vocab for c in t),
        )
    check()
    order = sampler.measure(snapshot.pairs)
    check()
    return vocab, dict(
        manifest=snapshot.manifest,
        distinct=len(snapshot.pairs),
        characters=counts,
        classes=Counter(snapshot.classes),
        families=snapshot.families,
        declarations=snapshot.declarations,
        order=order,
        tokenizer=dict(
            training_manifest=snapshot.manifest,
            minimum_count=20,
            controls=4,
            vocab_sha256=sha256(
                json.dumps(vocab, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
        ),
        execution=False,
    )
