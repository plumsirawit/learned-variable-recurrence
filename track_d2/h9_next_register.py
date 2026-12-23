"""Register a separate immutable candidate only after replaying both role dedup decisions."""

from pathlib import Path
import json
import os
import sys
from . import h9_confirm as c, shards, h9_next_pack as p
from .h9_trial_pack import s, v, t, pin, encode
from .shards import require
from .e_opt import OUT
from .native87 import guard, PRIVATE, sha
from .cpu_budget import reserve
from .custody_return import immutable

CONFIRM = "abb85cb85188e9585d90c24b60658b3c4be549a9064fc9ee685a777d5349d259"


def audit():
    guard()
    old = p.prior()
    views = c.load("h9_next_views1.json", p.RECEIPT, p.nxt.__file__)
    pack = c.load("h9_next_pack1.json", CONFIRM, p.__file__)
    copies = {}
    for key, first in (("views", views), ("pack", pack)):
        data = (OUT / f"h9_next_{key}3.json").read_bytes()
        copies[key] = pin(data)
        doc = json.loads(data)
        doc.pop("stages")
        require(doc == first)
    digest = pack["shadow"]
    require(pack["receipt"] == p.RECEIPT and pack["base"] == old["snapshot"])
    meta, offers = s.verified()
    prior = t.private(PRIVATE / "h9-shadow-1")
    base = json.loads((prior / pack["base"]).read_bytes())
    require(base["parents"][-1] == old["parent"])
    roles = ("source", "whole")
    known = {k: set() for k in roles}
    for file in [
        s.BASE / "direct.jsonl",
        *(s.paths(k)[0] / "direct.jsonl" for k in offers),
    ]:
        guard()
        with file.open("rb") as stream:
            for kind, uid, x, y in map(json.loads, stream):
                if kind in known:
                    require(pin((x + y).encode()) == uid)
                    known[kind].add(uid)
    for kind, uid, x, y in p.previous.role_rows():
        require(pin((x + y).encode()) == uid)
        known[kind].add(uid)
    rows = list(p.role_rows("1"))
    require(rows == list(p.role_rows("3")))
    require(
        pin(encode([pack["receipt"], pack["implementation"], pin(encode(rows))]))
        == pack["parent"]
    )
    tok = s.Tokenizer.from_file(str(s.BASE / "tokenizer.json"))
    selected = {k: [] for k in roles}
    for kind, uid, ids, left, right in s.packed_batch(tok, meta["controls"], rows):
        if uid not in known[kind]:
            known[kind].add(uid)
            selected[kind].append(
                (
                    uid,
                    s.np.asarray(ids, dtype="<u2").tobytes(),
                    left + 2 if right else 0,
                )
            )
    chosen = [uid for uid, *_ in selected["whole"]]
    require(chosen == [uid for uid, *_ in selected["source"]] and len(chosen) == 1769)
    for n in "13":
        guard()
        folder = t.private(PRIVATE / ("h9-next-views-" + n))
        for name, h in dict(views["files"], manifest=views["manifest"]).items():
            require(
                pin(
                    t.read(folder, name + (".json" if name == "manifest" else ".jsonl"))
                )
                == h
            )
        root = t.private(PRIVATE / ("h9-next-shadow-" + n))
        file = s.private(root / digest)
        require(sha(file) == digest)
        doc = json.loads(file.read_bytes())
        require(
            doc["config"] == base["config"]
            and doc["parents"] == base["parents"] + [pack["parent"]]
        )
        require(
            doc["chunks"][: len(base["chunks"])] == base["chunks"]
            and doc["totals"] == base["totals"] + [pack["delta"]]
        )
        require(s.verify_read(root, digest, doc) == pack["counts"])
        for kind in roles:
            stream = shards.read(root, digest, kind)
            for _, raw, start in shards.read(prior, pack["base"], kind):
                require(next(stream)[1:] == (raw, start))
            for (_, raw, start), (_, data, loss) in zip(
                stream, selected[kind], strict=True
            ):
                require((raw, start) == (data, loss))
    answers = {
        pin(raw[2 * start : -2]) for _, raw, start in shards.read(root, digest, "whole")
    }
    evidence = json.loads(t.read(folder, "manifest.json"))
    require(
        evidence["software"] == sha(Path(p.nxt.__file__))
        and evidence["teacher"] is None
    )
    return dict(
        status="candidate",
        snapshot=digest,
        base=pack["base"],
        parent=pack["parent"],
        confirmation=CONFIRM,
        roles=views["manifest"],
        role_files=views["files"],
        paired=evidence["paired"],
        register=evidence["register"],
        grants=evidence["grants"],
        ancestry=evidence["ancestry"],
        compiled=evidence["compiled"],
        review_index=evidence["review"],
        predecessor=p.CANDIDATE,
        independent_receipts=copies,
        tokenizer=meta["tokenizer"],
        loader=sha(Path(shards.__file__)),
        review="GREEN",
        license=evidence["license"],
        teacher=None,
        selected=pin(encode(chosen)),
        proofs=len(chosen),
        delta=pack["delta"],
        counts=pack["counts"],
        distinct_answers=len(answers),
        uses=["source_lm", "proof_supervision"],
        training=False,
        release=False,
        implementation=sha(Path(__file__)),
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(
        label.isdigit()
        and len(os.sched_getaffinity(0)) == 1
        and os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    )
    with reserve("eo_h9nextregister" + label, 100, 1):
        doc = audit()
        guard()
        immutable(
            OUT / "h9_next_candidate.json",
            (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode(),
        )
