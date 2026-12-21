"""Rebuild direct-only tokenizer and packs from the positively reviewed release graph."""

from pathlib import Path
import json
import sys
from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers

from .corpus import sha
from .policy_v4 import reviewed
from .f2_bpe import RESERVED
from .f2_pack import pack_to
from .frontier import check, digest
from .release import stamp, authorize
from .release_audit import write

SIZE = 8192


def build(base, dest):
    check()
    manifest = reviewed(base, "tokenizer")
    direct = manifest["direct"]
    graph = manifest["lineage"]
    for k in ("pretraining", "supervision"):
        authorize(graph, direct, k)
    dest.mkdir(mode=0o700)
    raw = base / "direct.jsonl"
    parents = json.loads((base / "direct-parents.json").read_bytes())
    examples = []
    fit = []
    ids = []
    for k, u, x, y in map(json.loads, raw.open()):
        role = parents[u]["role"]
        if (
            digest(x + y) != u
            or k not in {"dense": ("source", "definition"), "sft": ("whole", "segment")}[role]
        ):
            raise ValueError("source or role drift")
        examples.append((k, u, x, y))
        if role == "dense" and int(u, 16) % 37:
            if y:
                raise ValueError("dense target")
            fit.append(x)
            ids.append(u)
    fit_id = write(dest / "fit.json", ids)

    def add(kind, h, links, uses, **kw):
        node = dict(
            kind=kind,
            sha256=h,
            parents=links,
            uses=uses,
            status="GREEN",
            teacher=None,
            release_approved=False,
            **kw
        )
        key = stamp(node)
        graph[key] = node
        return key

    uses = ["tokenizer", "pretraining", "supervision"]
    fit_key = add("fit", stamp(fit), [direct], uses, parent_ids=fit_id, strings=len(ids))
    authorize(graph, fit_key, "tokenizer")
    hashes = []
    for name in ("tokenizer", "repeat"):
        check()
        t = Tokenizer(models.BPE())
        t.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        t.decoder = decoders.ByteLevel()
        t.train_from_iterator(
            fit,
            trainers.BpeTrainer(
                vocab_size=SIZE - len(RESERVED),
                min_frequency=2,
                initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
                show_progress=False,
            ),
        )
        if t.get_vocab_size() != SIZE - len(RESERVED):
            raise ValueError("insufficient eligible data")
        path = dest / (name + ".json")
        t.save(str(path))
        hashes.append(sha(path))
    if len(set(hashes)) != 1:
        raise ValueError("rebuild drift")
    codes = dict(zip(RESERVED, range(SIZE - len(RESERVED), SIZE), strict=True))
    token = add("tokenizer", hashes[0], [fit_key], uses, controls=codes)
    receipt = pack_to(dest / "packed", t, codes, examples, sha(raw), hashes[0], SIZE)
    if receipt["vocab"] != SIZE or set(receipt["controls"].values()) != set(
        range(SIZE - len(RESERVED), SIZE)
    ):
        raise ValueError("control or vocabulary drift")
    packs = {
        k: add(
            "pack",
            v,
            [token, direct],
            ["pretraining" if k.startswith("dense") else "supervision"],
            role=k,
        )
        for k, v in receipt["files"].items()
    }
    for k, h in packs.items():
        authorize(graph, h, "pretraining" if k.startswith("dense") else "supervision")
    keys = authorize(graph, direct, "tokenizer") | {token, fit_key, *packs.values()}
    release = dict(
        version=1,
        tokenizer=token,
        fit=fit_key,
        packs=packs,
        direct=direct,
        lineage={k: graph[k] for k in keys},
        release_approved=False,
    )
    receipt.update(
        rights=write(dest / "lineage.json", release),
        fit_ids=fit_id,
        fit_count=len(ids),
        status="GREEN",
        release_approved=False,
    )
    write(dest / "manifest.json", receipt)
    return receipt


if __name__ == "__main__":
    print(json.dumps(build(*map(Path, sys.argv[1:])), indent=2))
