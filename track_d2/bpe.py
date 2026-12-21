"""Frozen 16k byte BPE trained exclusively on dense records. Rebuild twice."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
from hashlib import sha256
import json

from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders

from .frontier import W, ROOT, check, digest
from .corpus import HERE, sha
from .pack import BOS

E = HERE.parent / "reports/track_d2/ready"


def evidence(name):
    return json.loads((E / (name + ".json")).read_text())


def documents(k):
    path = W / "papers" / k
    if sha(path) != evidence("rights")["shards"][k]:
        raise ValueError("paper index drift")
    with path.open() as f, (ROOT / "screen2" / (k + ".text")).open("rb") as data:
        for r in map(json.loads, f):
            data.seek(r["offset"])
            raw = data.read(r["size"])
            if sha256(b" ".join(raw.lower().split())).hexdigest() != r["digest"]:
                raise ValueError("paper drift")
            yield r["id"], raw.decode()


def rows(name):
    path = {
        "dense": W / "dense.jsonl",
        "intake2": W / "screened/files.jsonl",
        "more": W / "more/files.jsonl",
        "simple": W / "simple.jsonl",
    }[name]
    if sha(path) != evidence(name)["sha"]:
        raise ValueError("input drift")
    with path.open() as src:
        yield from map(json.loads, src)


def sample():
    # Approximately 1/8 of Lean records and 1/16 of supplementary source by content.
    for origin, mod in [("dense", 8), ("intake2", 16)]:
        for row in rows(origin):
            if int(digest(row["text"])[:8], 16) % mod == 0:
                yield row["kind"], row["text"][:16000]
    for name in sorted(evidence("rights")["shards"]):
        path = W / "papers" / name
        if sha(path) != evidence("rights")["shards"][name]:
            raise ValueError("index")
        with path.open() as f, (ROOT / "screen2" / (name + ".text")).open("rb") as data:
            for r in map(json.loads, f):
                if int(digest(r["id"])[:8], 16) % 32:
                    continue
                data.seek(r["offset"])
                raw = data.read(r["size"])
                if sha256(b" ".join(raw.lower().split())).hexdigest() != r["digest"]:
                    raise ValueError("bad paper")
                yield "prose", raw.decode()[:16000]


def tokenizer():
    raise RuntimeError("Pre-F2 tokenizer quarantined")
    path = W / "bpe/tokenizer.json"
    if sha(path) != evidence("bpe")["sha"]:
        raise ValueError("tokenizer drift")
    return Tokenizer.from_file(str(path))


def build():
    check()
    out = W / "bpe"
    out.mkdir(mode=0o700)
    data = []
    counts = Counter()
    for kind, text in sample():
        data.append(text)
        counts[kind] += len(text.encode())
    paths = []
    for n in ["tokenizer", "repeat"]:
        check()
        tok = Tokenizer(models.BPE())
        tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        tok.decoder = decoders.ByteLevel()
        tok.train_from_iterator(
            data,
            trainers.BpeTrainer(
                vocab_size=BOS,
                initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
                show_progress=False,
                min_frequency=2,
            ),
        )
        if tok.get_vocab_size() != BOS:
            raise ValueError("unexpected vocab")
        path = out / (n + ".json")
        tok.save(str(path))
        paths.append(sha(path))
    if len(set(paths)) != 1:
        raise ValueError("BPE repeat drift")
    for s in ["\t∀ x : ℕ, x ≤ x := by\n  exact le_rfl\n", "🧮 <BOS> α₁ ≠ e\u0301\r\n", *data[::41]]:
        if tok.decode(tok.encode(s).ids) != s:
            raise ValueError("lossy")
    print(
        json.dumps(dict(vocab=BOS + 4, sha=paths[0], repeat=paths[1], bytes=counts, strings=len(data)))
    )


if __name__ == "__main__":
    build()
