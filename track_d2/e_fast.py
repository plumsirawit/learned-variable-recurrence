"""E-Fast receipt-only shadow comparison. No change to any live gate."""

from collections import Counter
import json
from pathlib import Path

from .h9_owner import ENGINE, PINS
from .native87 import PRIVATE, guard, sha
from .cpu_budget import reserve
from .e_opt import measure, STAGES, OUT
from .custody_return import immutable
from .shards import require

SUMMARY = "256926640b2ef6a7a06dfd11e4b39ad91673bebc7689be80fee7c536646e6e1e"


def shadow():
    code = PRIVATE.parent / "lvr-track-e/track_e"
    require(all(sha(code / f) == digest for f, digest in (PINS | ENGINE).items()))
    from track_e import h9_owner as w, replay88 as r
    from track_e.digest_offer import pin, encode

    require(Path(w.__file__).resolve() == code / "h9_owner.py")
    project = w.h9_outcomes.PROJECT
    with measure("paired"):
        previous, ids, by_path = w.paired(PRIVATE, guard, project)
        raw = w.t.read(PRIVATE, "summaryH9owner-g.json")
        require(pin(raw) == SUMMARY)
        doc = json.loads(raw)
        require(doc["paired"] == w.EVIDENCE and doc["project"] == project)
        require(
            not doc["uses"] and not doc["admitted"] and doc["dependency_rights_pending"]
        )
        require(doc["matched"] == doc["submitted"] == len(ids))
        dest = w.t.private(PRIVATE / ("owners-" + doc["key"]))
        raw = w.t.read(dest, "owners-" + doc["receipt"] + ".json")
        require(pin(raw) == doc["receipt"])
        owners = json.loads(raw)
        require(
            owners.keys() == by_path.keys()
            and doc["files"] == {"completed": len(owners)}
        )
    with measure("verified_build"):
        root, built, inventory, origin = r.library(PRIVATE, guard, project)
        require(inventory == previous["inventory"])
    with measure("compiled_imports"):
        closure = set()
        confirmed = set()
        for path, rec in owners.items():
            guard()
            require(
                set(rec["ok"]) == by_path[path] and len(rec["ok"]) == len(by_path[path])
            )
            raw = w.t.read(dest, rec["output"])
            require(pin(raw) == rec["output"] and raw.endswith(b"COMPLETE\n"))
            (imports,) = [
                json.loads(line[8:])
                for line in raw.splitlines()
                if line.startswith(b"IMPORTS ")
            ]
            require(
                pin(encode(sorted(imports))) == rec["imports"]
                and len(imports) == len(set(imports))
            )
            native = {
                k.replace(".", "/") + ".lean"
                for k in imports
                if k.split(".")[0] == project
            }
            require(
                path in native
                and native == set(rec["native"])
                and native <= built.keys()
            )
            closure.update(native)
            require(confirmed.isdisjoint(rec["ok"]))
            confirmed.update(rec["ok"])
        require(confirmed == ids)
    with measure("additional_rights"):
        header = (r.audit.rec.ROOT / "rights88.json").read_bytes()
        require(pin(header) == r.RIGHTS)
        review = json.loads(header)
        folder = PRIVATE / (
            "geometry-rights88-" + pin(encode([review["review"], review["reviewer"]]))
        )
        raw = w.t.read(folder, "index.json")
        require(pin(raw) == review["index"])
        index = json.loads(raw)
        counts = Counter()
        for path in sorted(closure):
            guard()
            rec = index[path]
            require(
                not rec["uses"]
                and rec["local"]
                and rec["status"] in ("explicit", "supplement", "inherited")
            )
            require(
                rec["source"]
                == built[path]["source"]
                == pin(w.t.read(origin, rec["source"], 4 << 20))
            )
            target = Path(path).with_suffix(".olean")
            require(
                rec["compiled"]
                == built[path]["files"][target.name]
                == pin(w.t.read(root / "library" / target.parent, target.name))
            )
            counts[rec["status"]] += 1
    # Compiled receipts were requested only for paired positives. Do not
    # extrapolate this agreement to unevaluated forward-only differences.
    return dict(
        summary=SUMMARY,
        paired=w.EVIDENCE,
        modules=len(owners),
        closure=len(closure),
        closure_digest=pin(encode(sorted(closure))),
        native_rights=counts,
        matched=len(confirmed),
        matched_digest=pin(encode(sorted(confirmed))),
        outside_grant_modules=doc["outside_grant_modules"],
        affected=doc["affected"],
        additional_reverse_discrepancies=0,
        stages=STAGES,
        uses=[],
        admitted=0,
        training_authorization=False,
        release=False,
    )


if __name__ == "__main__":
    with reserve("eo_fastclosure", 180, 1):
        guard()
        result = shadow()
        guard()
        immutable(
            OUT / "fast_closure.json",
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
        print(result["matched"], result["closure"], result["native_rights"])
