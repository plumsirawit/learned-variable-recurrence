"""Count historical statement tokens charged as proof responses without rewriting the data."""

from collections import Counter
import json
from pathlib import Path
from tokenizers import Tokenizer
from .amended import PAIRS, load, read_graph
from .bound_check import split
from .corpus import sha
from .night import active, OUT
from .value_pack import BOUNDS


def audit(version, shifts):
    b, g, _ = PAIRS[version]
    _, m = read_graph(version)
    tok = Tokenizer.from_file(str(g / "tokenizer.json"))
    loss = {
        u: int(cnt) - 1
        for line in (g / "packed/sft.idx").read_text().splitlines()
        for _, kind, u, off, n, cnt in [line.split()]
        if kind == "whole"
    }
    stats = Counter()
    with (b / "direct.jsonl").open() as f:
        for k, u, x, y in map(json.loads, f):
            if k != "whole" or not shifts[u]:
                continue
            a, z = split(x, y, shifts[u])
            s = y[: -len(z)]
            if x + s != a or not s:
                raise ValueError("shift")
            head = tok.encode(s).ids
            proof = tok.encode(z).ids
            original = tok.encode(y).ids
            if len(original) != loss[u] or tok.decode(head) != s or tok.decode(proof) != z:
                raise ValueError("encoding")
            if head + proof != original:
                raise ValueError("boundary merges")
            stats.update(
                whole=1,
                statement_labels=len(head),
                actual_proof_labels=len(proof),
                bytes=len(s.encode()),
            )
    return dict(
        manifest=sha(g / "manifest.json"),
        tokenizer=m["tokenizer"],
        before=m["channels"]["whole"]["answer"],
        corrected=m["channels"]["whole"]["answer"] - stats["statement_labels"],
        affected=stats,
    )


def main():
    active()
    p = OUT / "bounds6"
    if sha(p / "receipt.json") != BOUNDS or load(p / "receipt.json")["shifts"] != sha(
        p / "shifts.json"
    ):
        raise ValueError("binding")
    shifts = load(p / "shifts.json")
    print(
        json.dumps(
            dict(
                v2=audit(2, shifts),
                v3=audit(3, shifts),
                bounds=BOUNDS,
                code=sha(Path(__file__)),
                training_authorization=False,
                release_approved=False,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
