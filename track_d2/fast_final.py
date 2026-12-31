"""Matched end of the frozen comparison. No input from benchmark custody or grants inferred."""

import json
import os
from pathlib import Path
import shutil
import sys
from . import scale_store as s, shards, fast_validate as val, h9_trial_pack as prior
from .native87 import PRIVATE, guard, sha
from .shards import require
from .cpu_budget import reserve
from .custody_return import immutable
from .e_opt import measure, STAGES, OUT
from track_e import fast_eligible as e, fast_rows, transport as t
from track_e.digest_offer import pin, encode

VALIDATION = "0584a2e55a82d903016043111eff93f8fb389a8983b10fdffbeebbf169b22c69"
CONSUMER = "8a911d119511ebab53efcd7879f111a33b6c36f396e10ea00ae257def2cccead"


def scoped():
    with measure("join"):
        raw = (OUT / "fast_validate.json").read_bytes()
        require(pin(raw) == VALIDATION and sha(Path(e.__file__)) == CONSUMER)
        doc = json.loads(raw)
        require(
            doc["equivalent"]
            and doc["implementation"] == sha(Path(val.__file__))
            and doc["join"] == sha(Path(fast_rows.__file__))
        )
        rows = fast_rows.cohort(PRIVATE, guard, "validation")
        require(pin(encode(rows)) == doc["rows"])
        passed = {w[-1] for row in rows for w in row["wanted"]}
        for pair in doc["rounds"]:
            for arm in pair:
                require(len(arm) == 2 and {a["reverse"] for a in arm} == {False, True})
                for a in arm:
                    require(
                        not a["errors"]
                        and a["matches"] == len(passed)
                        and a["identities"] == pin(encode(sorted(passed)))
                    )
        raw = t.read(PRIVATE / "joint-validation", "owners.json")
        require(pin(raw) == doc["owner_receipt"])
        owners = json.loads(raw)
        require(passed <= set().union(*(v["ok"] for v in owners.values())))
        raw = (OUT / "fast_gap.json").read_bytes()
        require(pin(raw) == doc["gap"])
        builds = json.loads(raw)["builds"]
    with measure("rights"):
        allowed = e.dependencies(PRIVATE, guard, owners, builds)
    with measure("selection_and_roles"):
        verified = e.eligible(PRIVATE, guard, passed, s.formal)
        revoked = set(
            json.loads((e.h.hg.REPORT / "lineage.json").read_bytes()).get("revoked", [])
        )
        records = []
        for uid, item in sorted(verified.items()):
            guard()
            path = item["path"]
            require(uid in owners[path]["ok"] and uid in passed)
            if not allowed[path]:
                continue
            require(
                not revoked.intersection(
                    [item["packet"], item["subset"], *item["roles"].values()]
                )
            )
            ex, audit, _ = item["view"]
            require(ex["example_id"] == uid and audit["rights"] == "Apache-2.0")
            head, body = ex["input_lean"], ex["target_lean"]
            require(item["source"][0]["input_lean"] == head + body)
            for row in [
                ["source", audit["original_sha256"], head + body, ""],
                ["whole", audit["original_sha256"], head, body],
            ]:
                s.valid(row, 0)
                records.append(row)
        folder = t.private(PRIVATE / "joint-validation")
        data = encode(
            dict(
                validation=VALIDATION,
                consumer=CONSUMER,
                role_evidence=verified,
                rows=records,
                uses=[],
            )
        )
        parent = t.put(folder, "binding-" + pin(data) + ".json", data)
        require(t.read(folder, "binding-" + parent + ".json") == data)
    return records, parent


def run(label):
    records, parent = scoped()
    with measure("prefix"):
        m, offers = s.verified()
        files = [
            s.BASE / "direct.jsonl",
            *(s.paths(k)[0] / "direct.jsonl" for k in offers),
        ]
        hashes = [m["records"], *(v["files"]["direct.jsonl"] for v in offers.values())]
        parents = [s.screened_verify.CURRENT, *(r["pin"] for r in s.OFFERS.values())]
        tok = s.Tokenizer.from_file(str(s.BASE / "tokenizer.json"))
        for store in (s.STAGED, s.FRESH):
            path = s.private(s.ROOT / store / prior.BASE)
            require(sha(path) == prior.BASE)
        ref = json.loads(path.read_bytes())
        config = ref["config"]
        require(
            ref["parents"] == parents
            and config["builder"] == sha(Path(s.__file__))
            and config["loader"] == sha(Path(shards.__file__))
        )
        require(
            config["tokenizer"] == m["tokenizer"]
            and config["controls"] == m["controls"]
            and config["separate_views"]
        )
        require(not config["training"] and not config["release"])
        dest = t.directory(PRIVATE, "joint-pack-" + label)
        base = dest / "prefix"
        require(not base.exists())

        def blocks(i, offset):
            guard()
            if i < len(files):
                yield from s.stream(files[i], i, tok, m["controls"], offset)
                require(sha(files[i]) == hashes[i])
            elif records:
                require(i == len(files) and offset == 0)
                batch = []
                for role, uid, ids, left, right in s.packed_batch(
                    tok, m["controls"], records
                ):
                    require(len(ids) <= 4097)
                    batch.append(
                        (
                            role,
                            bytes.fromhex(uid),
                            s.np.asarray(ids, dtype="<u2").tobytes(),
                            left + 2 if right else 0,
                        )
                    )
                yield len(batch), batch

        require(
            shards.append(base, config, parents, blocks, s.guard) == (prior.BASE, ref)
        )
    outputs = []
    for slot in ("old0", "native0", "native1", "old1"):
        with measure("copy_" + slot):
            root = Path(shutil.copytree(base, dest / slot))
        with measure("pack_" + slot):
            digest, doc = shards.append(
                root, config, parents + [parent], blocks, s.guard
            )
        with measure("read_" + slot):
            counts = s.verify_read(root, digest, doc)
        outputs.append((digest, doc["totals"][-1], counts))
        require(outputs[-1] == outputs[0])
        print("checked", slot, flush=True)
    return dict(
        equivalent=True,
        validation=VALIDATION,
        base=prior.BASE,
        consumer=CONSUMER,
        implementation=sha(Path(__file__)),
        stages=STAGES,
        admitted=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(
        label.isdigit()
        and len(os.sched_getaffinity(0)) == 1
        and os.environ["CUDA_VISIBLE_DEVICES"] == ""
    )
    with reserve("eo_fastfinal" + label, 385, 1):
        with measure("total"):
            result = run(label)
        guard()
        immutable(
            OUT / "fast_final.json",
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
