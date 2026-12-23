"""Internal first-source package. No model use, split, publication or new admission."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import os
import sys

from tokenizers import Tokenizer
from track_e import extended_claims as claims, extended_replay as replay, transport as t
from track_e.digest_offer import pin, encode

from . import scale_store as store, shards
from .cpu_budget import REPORTS, reserve
from .formalmath_fallback import SNAPSHOT
from .custody_return import immutable
from .native87 import guard, PRIVATE, sha
from .shards import require

PROJECT = replay.legacy.COMB
PROOF = "infinitarynative"
SOURCE = "source_" + PROOF
REV = "fc2c313e9355eb4aeb876129e1c1f827664c6bab"
LABELS = (PROOF, SOURCE)
SALT = "FormalMath-v0.1-replay-1"
OUT = REPORTS / "e_opt"


def bind():
    guard()
    m, offers = store.verified()
    parents = [
        store.screened_verify.CURRENT,
        *(v["pin"] for v in store.OFFERS.values()),
    ]
    files = {}
    for name in LABELS:
        manifest = offers[name]
        require(
            manifest["retained"] == 30
            and manifest["verified"] == manifest["admitted"] == 23
        )
        require(
            manifest["license"] == "Apache-2.0"
            and manifest["replay"] == offers[PROOF]["replay"]
        )
        for folder in store.paths(name):
            audit = t.read(folder, "audit.json")
            require(pin(audit) == manifest["audit"])
            require(
                Counter(json.loads(audit).values()) == {"admitted": 23, "build_hold": 7}
            )
        for filename in ("manifest.json", "direct.jsonl", "ancestry.jsonl"):
            data = [t.read(d, filename) for d in store.paths(name)]
            require(data[0] == data[1])
            files[name + "-" + filename] = data[0]
    raw = t.read(PRIVATE, "claims76-" + PROJECT + ".json")
    require(pin(raw) == offers[PROOF]["replay"][-1])
    review = json.loads(raw)
    require(
        review
        == claims.verify(
            PRIVATE, guard, PROJECT, review["lanes"], review["owner"], store.formal
        )
    )
    require(review["dependencies"]["revision"] == REV)
    origin, idx = claims.n.index(PRIVATE, guard, PROJECT)
    for k in ("LICENSE", "NOTICE"):
        files[k] = t.read(origin, idx[k])
        require(pin(files[k]) == review["dependencies"][k.lower()])
    files["claims.json"] = raw
    files["tokenizer.json"] = t.read(store.BASE, "tokenizer.json")
    require(pin(files["tokenizer.json"]) == m["tokenizer"])
    blocks = {}
    for label in (store.FRESH, store.STAGED):
        guard()
        root = store.private(store.ROOT / label)
        doc = t.read(root, SNAPSHOT)
        require(pin(doc) == SNAPSHOT)
        frozen = json.loads(doc)
        require(
            frozen["parents"] == parents
            and frozen["config"]["controls"] == m["controls"]
        )
        require(frozen["config"]["tokenizer"] == m["tokenizer"])
        for name in LABELS:
            i = parents.index(store.OFFERS[name]["pin"])
            role = "source" if name == SOURCE else "whole"
            [(parent, kind, h, count)] = [x for x in frozen["chunks"] if x[0] == i]
            require(
                count == 23
                and kind == role
                and frozen["totals"][i][role]["records"] == count
            )
            value = t.read(root, h)
            require(pin(value) == h and blocks.setdefault(role, h) == h)
            files[role + ".bin"] = value
    rows, pair = replay.link.linked(PRIVATE, guard, replay.link.SCOPES[0])
    require(pin(encode(pair)) == replay.PAIRS[0])
    metadata = {}
    tasks = defaultdict(list)
    accepted = {
        json.loads(row)[1]: json.loads(row)[0]
        for row in files[PROOF + "-ancestry.jsonl"].splitlines()
    }
    for q, x, r, f, _, _, status in rows:
        uid = q["example_id"]
        if uid not in accepted:
            continue
        require(
            status == "lexical_pass" and x["revision"] == REV and uid not in metadata
        )
        require(accepted[uid] == x["declaration"] and idx[x["path"]] == f["sha256"])
        tasks[x["path"]].append((q, x))
        metadata[uid] = dict(
            path=x["path"],
            offsets=x["offsets"],
            source=f["sha256"],
            assignment=q["row"]["syntax"]["assignment"],
            family=q["evidence"]["family"],
            type_sha256=replay.rr.e.ej.digest(q["type"]),
            attribution=f["attribution"],
            modification=r["modification"],
            receipt=q["receipt_sha256"],
        )
    require(len(metadata) == len(accepted) == 23)
    files["provenance.json"] = encode(metadata)
    plan = dict(
        schema="formal-math/private-subset-1",
        project=PROJECT,
        revision=REV,
        snapshot=SNAPSHOT,
        parents={k: store.OFFERS[k] for k in LABELS},
        controls=m["controls"],
        roles=blocks,
        grant_pair=replay.PAIRS[0],
        reader=sha(Path(replay.link.__file__)),
        reviewer=sha(Path(claims.__file__)),
        license="Apache-2.0",
        teacher=None,
        transform="verbatim original slices and frozen F2 BPE, separate roles",
        files={k: pin(v) for k, v in files.items()},
        review="GREEN-internal",
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[],
    )
    return files, plan, tasks


def recount(directory, digest):
    """Reload only the copied package, tokenize independently and check frozen binary boundaries."""
    raw = t.read(directory, "package.json")
    require(pin(raw) == digest)
    plan = json.loads(raw)
    require(set(os.listdir(directory)) == set(plan["files"]) | {"package.json"})
    require(not plan["training"] and not plan["release"] and not plan["uses"])
    files = {}
    for name, h in plan["files"].items():
        files[name] = t.read(directory, name)
        require(pin(files[name]) == h)
    tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
    meta = json.loads(files["provenance.json"])
    controls = plan["controls"]
    totals = Counter()
    views = {}
    for name in LABELS:
        role = "source" if name == SOURCE else "whole"
        manifest = files[name + "-manifest.json"]
        require(pin(manifest) == plan["parents"][name]["pin"])
        for key, h in json.loads(manifest)["files"].items():
            require(pin(files[name + "-" + key]) == h)
        rows = files[name + "-direct.jsonl"].splitlines()
        origins = files[name + "-ancestry.jsonl"].splitlines()
        blob = files[role + ".bin"]
        require(pin(blob) == plan["roles"][role])
        pos = 0
        views[role] = {}
        for line, origin in zip(rows, origins, strict=True):
            kind, uid, x, y = json.loads(line)
            ref, eid, _, receipt = json.loads(origin)
            require(
                kind == role
                and uid == ref == sha256((x + y).encode()).hexdigest()
                and uid not in views[role]
            )
            require(
                bool(y) == (role == "whole")
                and store.formal(x)
                and (not y or store.formal(y))
            )
            views[role][uid] = (x + y).encode()
            left, right = (tokenizer.encode(s).ids for s in (x, y))
            ids = left + [controls["eos"]]
            offset = 0
            if role == "whole":
                require(meta[eid]["receipt"] == receipt)
                begin, end = meta[eid]["offsets"]
                require(
                    begin + len(x.encode())
                    == meta[eid]["assignment"][1]
                    == end - len(y.encode())
                )
                ids = [
                    controls[role],
                    *left,
                    controls["response"],
                    *right,
                    controls["eos"],
                ]
                offset = len(left) + 2
                totals.update(answer_bpe=len(right), supervised_with_eos=len(right) + 1)
            else:
                totals.update(dense_bpe=len(left))
            n, start = shards.HEADER.unpack_from(blob, pos)
            pos += shards.HEADER.size
            require((n, start) == (len(ids), offset))
            require(
                blob[pos : pos + n * 2]
                == b"".join(i.to_bytes(2, "little") for i in ids)
            )
            pos += n * 2
        require(pos == len(blob) and len(views[role]) == len(meta) == 23)
    require(views["whole"] == views["source"])
    totals.update(
        proofs=len(meta),
        distinct_types=len({v["type_sha256"] for v in meta.values()}),
        families=len({v["family"] for v in meta.values()}),
        modules=len({v["path"] for v in meta.values()}),
    )
    return dict(totals)


def export(label):
    files, plan, tasks = bind()
    guard()
    raw = encode(plan)
    digest = pin(raw)
    folder = t.directory(PRIVATE, "fm-subset-" + digest)
    for name, data in files.items():
        immutable(folder / name, data)
    immutable(folder / "package.json", raw)
    clean = PRIVATE / ("fm-reload-" + label)
    clean.mkdir(mode=0o700)
    for name in [*files, "package.json"]:
        guard()
        immutable(clean / name, t.read(folder, name))
    counts = recount(clean, digest)
    require(counts["modules"] == len(tasks))
    return dict(
        package=digest,
        snapshot=SNAPSHOT,
        revision=REV,
        original=68,
        selected=30,
        build_hold=7,
        counts=counts,
        bytes=sum(map(len, files.values())) + len(raw),
        copies_checked=2,
        files=len(files) + 1,
        reload=True,
        eligible_for_redistribution=0,
        new_admissions=0,
        training=False,
        release=False,
        uses=[],
        implementation=sha(Path(__file__)),
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    with reserve("eo_fmexport", 155, 2):
        guard()
        result = export(label)
        guard()
        with (OUT / ("fm_export" + label + ".json")).open("x") as f:
            json.dump(result, f, sort_keys=True, indent=2)
            f.write("\n")
        print(result["counts"])
