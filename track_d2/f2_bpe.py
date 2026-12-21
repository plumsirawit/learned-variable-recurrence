"""Independent F2 vocabulary selection, with no imported tokenizer or model state."""

from collections import Counter
import json
import re
import sys

import numpy as np
from tokenizers import Tokenizer, models, pre_tokenizers, trainers, decoders

from .corpus import batches, sha
from .frontier import check, digest
from .f2_data import F, DENSE, SFT, evidence

IDENT = re.compile(r"[^\W\d][\w']*(?:\.[^\W\d][\w']*)*")
RESERVED = ("bos", "response", "eos", "pad", "state", "whole", "segment", "action")


def records():
    path = F / "formal/examples.jsonl"
    if sha(path) != evidence("records")["sha"]:
        raise ValueError("non-F2 corpus")
    with path.open() as f:
        for line in f:
            k, uid, x, y = json.loads(line)
            if k not in DENSE + SFT or not re.fullmatch("[0-9a-f]{64}", uid):
                raise ValueError("schema")
            yield k, uid, x, y


def retired():
    raise RuntimeError("Historical F2 tokenizer fitting is disabled by the rights amendment")


def fit(texts, n):
    retired()
    check()
    tok = Tokenizer(models.BPE())
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    tok.train_from_iterator(
        texts,
        trainers.BpeTrainer(
            vocab_size=n - len(RESERVED),
            min_frequency=2,
            initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
            show_progress=False,
        ),
    )
    if tok.get_vocab_size() != n - len(RESERVED):
        raise ValueError("capacity")
    path = F / "formal_bpe" / (str(n) + ".json")
    if path.exists():
        raise FileExistsError("immutable vocabulary")
    tok.save(str(path))
    return tok, sha(path)


def measure(tok, texts, names):
    c = Counter()
    sizes = []
    namesizes = []
    for batch in batches(texts, 512):
        for text, enc in zip(batch, tok.encode_batch_fast(batch), strict=True):
            ids = enc.ids
            if tok.decode(ids) != text:
                raise ValueError("round-trip")
            sizes.append(len(ids))
            c.update(
                bytes=len(text.encode()), positions=len(ids), texts=1, over2048=int(len(ids) > 2048)
            )
    for batch in batches(names, 512):
        namesizes.extend(len(enc.ids) for enc in tok.encode_batch_fast(batch))
    return dict(
        c,
        p95=float(np.percentile(sizes, 95)),
        id_mean=float(np.mean(namesizes)),
        id_p95=float(np.percentile(namesizes, 95)),
        identifiers=len(namesizes),
    )


def main(repeat):
    retired()
    check()
    if not repeat:
        (F / "formal_bpe").mkdir(mode=0o700)
    train = []
    diagnostic = []
    names = set()
    counts = Counter()
    for kind, uid, x, y in records():
        if kind not in DENSE:
            continue
        if int(uid, 16) % 37 == 0:
            diagnostic.extend(s for s in (x, y) if s)
            for s in (x, y):
                names.update(w for w in IDENT.findall(s) if len(w) >= 3)
        else:
            for s in (x, y):
                if s:
                    train.append(s)
                    counts[kind] += len(s.encode())
    if repeat:
        chosen = evidence("bpe")["choice"]
        target = evidence("bpe")["runs"][str(chosen)]["sha"]
        tok = Tokenizer(models.BPE())
        tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        tok.decoder = decoders.ByteLevel()
        tok.train_from_iterator(
            train,
            trainers.BpeTrainer(
                vocab_size=chosen - len(RESERVED),
                min_frequency=2,
                initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
                show_progress=False,
            ),
        )
        path = F / "formal_bpe/rebuilt.json"
        if path.exists():
            raise FileExistsError()
        tok.save(str(path))
        if sha(path) != target:
            raise ValueError("repeat drift")
        print(json.dumps(dict(sha=target, choice=chosen)))
        return
    results = {}
    for n in (8192, 16384, 32768):
        tok, h = fit(train, n)
        results[n] = dict(measure(tok, diagnostic, sorted(names)), embedding=n * 768, sha=h)
    cost = results[16384]["positions"]
    choice = (
        8192
        if results[8192]["positions"] <= 1.03 * cost
        else 32768 if results[32768]["positions"] <= 0.92 * cost else 16384
    )
    print(
        json.dumps(
            dict(
                choice=choice,
                runs=results,
                training_bytes=counts,
                training_strings=len(train),
                fit_digest=digest(json.dumps(train, ensure_ascii=False)),
                source=evidence("records")["sha"],
            )
        )
    )


def load():
    spec = evidence("bpe")
    size = spec["choice"]
    path = F / "formal_bpe" / (str(size) + ".json")
    expected = spec["runs"][str(size)]["sha"]
    if (
        sha(path) != expected
        or evidence("rebuild")["sha"] != expected
        or spec["source"] != evidence("records")["sha"]
    ):
        raise ValueError("unauthorized vocabulary")
    return Tokenizer.from_file(str(path)), dict(
        zip(RESERVED, range(size - len(RESERVED), size), strict=True)
    )


if __name__ == "__main__":
    main(sys.argv[1:] == ["repeat"])
