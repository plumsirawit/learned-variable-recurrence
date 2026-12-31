"""New theorem-only candidate from the positive projection. No model entry point."""

from collections import Counter
import json
from pathlib import Path
import sys
from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers

from .amended import PAIRS, read_graph, load
from .corpus import sha
from .f2_data import formal
from .f2_pack import pack_to
from .frontier import digest
from .green_pack import SIZE, RESERVED
from .green_verify import reconcile
from .night import active, OUT
from .release import authorize, stamp, encode
from .release_audit import write
from .value_verify import CURRENT, require_syntax
from .value_pack import BOUNDS

ALLOW = "2c32fdf70d6993737b52465373709382f08181bcd4cd277f94f83eb71ce5f3f1"


def build(label):
    active()
    if label not in ("screened_a", "screened_b"):
        raise ValueError("destination")
    directory = OUT / label
    directory.mkdir(mode=0o700)
    path = OUT / "screening2/allow.json"
    if sha(path) != ALLOW:
        raise ValueError("authorization list")
    allowed = dict(load(path))
    root = OUT / "syntax_a"
    m = load(root / "manifest.json")
    old = load(root / "lineage.json")
    if (
        sha(root / "manifest.json") != CURRENT
        or sha(root / "lineage.json") != m["rights"]
        or sha(root / "direct.jsonl") != m["records"]
    ):
        raise ValueError("input")
    graph = old["lineage"]
    require_syntax(graph, old["packs"]["sft.bin"])
    fit_ancestor, _ = read_graph(3)
    fit_root = fit_ancestor["direct"]
    fit_set = set(load(PAIRS[3][1] / "fit.json"))
    fit_rows = {}
    with (PAIRS[3][0] / "direct.jsonl").open("rb") as f:
        for k, u, x, y in map(json.loads, f):
            if k == "source" and u in fit_set and not y and digest(x) == u:
                fit_rows[u] = x
    keep = authorize(graph, fit_root, "tokenizer") | authorize(graph, old["direct"], "pretraining")
    keep |= authorize(graph, old["direct"], "supervision")
    graph = {k: graph[k] for k in sorted(keep)}
    if any(n["kind"] in ("pack", "tokenizer", "fit", "checkpoint") for n in graph.values()):
        raise ValueError("inherited model or vocabulary")
    rows = []
    ids = []
    matched = set()
    with (root / "direct.jsonl").open("rb") as fp:
        for k, u, x, y in map(json.loads, fp):
            a = stamp(["v6", u])
            if a not in allowed:
                continue
            if (
                digest(x + y) != u
                or not formal(x)
                or (y and not formal(y))
                or k
                not in {"formal_lm": ["source"], "proof_supervision": ["whole", "segment"]}[
                    allowed[a]
                ]
                or bool(y) != (k != "source")
            ):
                raise ValueError("content")
            if k == "segment":
                if a not in matched:
                    raise ValueError("orphan")
            else:
                if a in matched:
                    raise ValueError("duplicate")
                matched.add(a)
            if k == "source" and fit_rows.get(u) == x:
                ids.append(u)
            rows.append([k, u, x, y])
    if matched != set(allowed) or Counter(allowed.values()) != {
        "formal_lm": 24563,
        "proof_supervision": 12044,
    }:
        raise ValueError("selection")
    with (directory / "direct.jsonl").open("xb") as f:
        for r in rows:
            f.write(encode(r) + b"\n")
    records = sha(directory / "direct.jsonl")

    def add(kind, value, parents, uses, **kw):
        obj = dict(
            kind=kind,
            sha256=value,
            parents=parents,
            uses=uses,
            status="GREEN",
            teacher=None,
            release_approved=False,
            selection=ALLOW,
            proof_gate=BOUNDS,
            **kw
        )
        key = stamp(obj)
        graph[key] = obj
        for use in uses:
            authorize(graph, key, use)
        return key

    direct = add(
        "direct",
        records,
        [old["direct"]],
        ["pretraining", "supervision"],
        modifications="Positive theorem parents and inherited syntax-confirmed proof segments only.",
    )
    fit = [fit_rows[u] for u in ids]
    uses = ["tokenizer", "pretraining", "supervision"]
    fk = add(
        "fit",
        stamp(fit),
        [fit_root],
        uses,
        parent_ids=write(directory / "fit.json", ids),
        strings=len(ids),
    )
    active()
    tok = Tokenizer(models.BPE())
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    tok.train_from_iterator(
        fit,
        trainers.BpeTrainer(
            vocab_size=SIZE - len(RESERVED),
            min_frequency=2,
            initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
            show_progress=False,
        ),
    )
    if tok.get_vocab_size() != SIZE - len(RESERVED):
        raise ValueError("capacity")
    codes = dict(zip(RESERVED, range(SIZE - len(RESERVED), SIZE), strict=True))
    tok.save(str(directory / "tokenizer.json"))
    vocab = sha(directory / "tokenizer.json")
    token = add("tokenizer", vocab, [fk], uses, controls=codes)
    packed = pack_to(directory / "packed", tok, codes, rows, records, vocab, SIZE)
    packs = {}
    for k, v in packed["files"].items():
        dense = k.startswith("dense")
        packs[k] = add(
            "pack",
            v,
            [token, direct],
            ["pretraining" if dense else "supervision"],
            role=k,
            objective="formal_lm" if dense else "portable_whole_segment",
            outer_value=BOUNDS,
        )
    require_syntax(graph, packs["sft.bin"])
    rights = write(
        directory / "lineage.json",
        dict(
            lineage=graph,
            direct=direct,
            tokenizer=token,
            fit=fk,
            packs=packs,
            training_authorization=False,
            release_approved=False,
        ),
    )
    packed.update(
        rights=rights,
        selection=ALLOW,
        source_manifest=CURRENT,
        proof_gate=BOUNDS,
        training_authorization=False,
        release_approved=False,
    )
    manifest = write(directory / "manifest.json", packed)
    checks = reconcile(directory, directory, packed)
    active()
    result = dict(
        manifest=manifest,
        rights=rights,
        tokenizer=vocab,
        fit=len(ids),
        records=records,
        code=sha(Path(__file__)),
        dense=packed["dense_content"],
        channels=packed["channels"],
        checks=checks,
        track_e_included=False,
        training_authorization=False,
        release_approved=False,
    )
    write(directory / "receipt.json", result)
    print(json.dumps(result))


if __name__ == "__main__":
    build(sys.argv[1])
