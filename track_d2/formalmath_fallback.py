"""Read-only fallback inventory. No export, split derivation, or model access."""
import json
from pathlib import Path
import os
from .cpu_budget import REPORTS, reserve
from .shards import require
from .native87 import guard, sha

SNAPSHOT = "d30645f2163191db75fb98915383fb0b7a0fbe8c0e4d2bfde0fa5fa4e56590ff"


def inventory():
    from . import scale_store as store
    m, offers = store.verified()
    parents = [store.screened_verify.CURRENT, *(entry["pin"] for entry in store.OFFERS.values())]
    require(list(offers) == list(store.OFFERS))
    result = None
    for label in [store.FRESH, store.STAGED]:
        store.guard()
        root = store.private(store.ROOT / label)
        manifest = store.private(root / SNAPSHOT)
        require(sha(manifest) == SNAPSHOT)
        doc = json.loads(manifest.read_bytes())
        cfg = doc["config"]
        require(doc["parents"] == parents and cfg["controls"] == m["controls"])
        require(cfg["tokenizer"] == m["tokenizer"] and cfg["separate_views"])
        require(cfg["loader"] == sha(Path(store.shards.__file__)))
        require(cfg["builder"] == sha(Path(store.__file__)))
        require(not cfg["training"] and not cfg["release"])
        totals = store.verify_read(root, SNAPSHOT, doc)
        dense = totals["source"]["positions"] - totals["source"]["records"]
        require((dense, totals["whole"]["records"], totals["whole"]["answer"]) ==
                (3965111, 28437, 1414034))
        row = dict(snapshot=SNAPSHOT, roles=totals, dense_content=dense, tokenizer=cfg["tokenizer"],
                   parents=len(parents), chunks=len(doc["chunks"]), builder=cfg["builder"],
                   loader=cfg["loader"], registry=cfg["registry"])
        require(result is None or result == row)
        result = row
    guard()
    return dict(internal=result, copies=2, cleared_for_redistribution=0,
                release=False, training=False, new_admissions=0)


if __name__ == "__main__":
    os.umask(0o077)
    guard()
    target = REPORTS / "e_opt/formalmath_fallback.json"
    require(not target.exists())
    with reserve("eo_fallback", 65, 2):
        receipt = inventory()
        with target.open("x") as f:
            json.dump(receipt, f, sort_keys=True, indent=2)
            f.write("\n")
        print(receipt["internal"]["roles"])
