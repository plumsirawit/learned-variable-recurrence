"""Read-only private v4 reconciliation against the public engineering index."""

from pathlib import Path
import json

from . import check_projection, green_verify, projection
from .corpus import sha
from .night import active, OUT
from .policy_v4 import SOURCES, PACK, binding, verify_pack
from .release import authorize, stamp
from .replay import runtime

REPORT = Path(__file__).resolve().parents[1] / "reports/track_d2"


def read(path):
    return json.loads(path.read_bytes())


def pair(a, b):
    def tree(root):
        files = {}
        for p in root.rglob("*"):
            if p.is_symlink():
                raise ValueError("unexpected link")
            if p.is_file():
                files[str(p.relative_to(root))] = sha(p)
        return files

    active()
    first = tree(a)
    if not first or first != tree(b):
        raise ValueError("replication")
    return stamp(first)


def policy(registry, key, graph, metadata):
    item = registry["datasets"][key]
    if (
        registry["policy"] != "green-v1"
        or registry["release_approved"] is not False
        or registry["weights"]["approved_checkpoints"] != []
        or registry["weights"]["demo29"]["release_approved"] is not False
        or item["assessment"] != "GREEN"
        or item["release_approved"] is not False
        or item["teacher"] is not None
        or item["trained"] is not False
        or item["training_authorization"] is not False
        or item["tokenizer"] != metadata["tokenizer"]
        or item["source"] != graph["direct"]
    ):
        raise ValueError("registry")
    if key == "direct_v4":
        if (
            item["source_lineage"] != sha(SOURCES / "lineage.json")
            or item["manifest"] != sha(PACK / "manifest.json")
            or item["rights"] != sha(PACK / "lineage.json")
            or item["fit_ids"] != sha(PACK / "fit.json")
            or item["history"] != read(SOURCES / "receipt.json")["audit"]
            or item["source_revisions"] != sorted(read(SOURCES / "lineage.json")["sources"])
            or item["reviewed_uses"]
            != ["dense_tokenizer_fit", "dense_pretraining", "whole_and_segment_supervision"]
        ):
            raise ValueError("register")
    else:
        path = OUT / "views_a" / key.removeprefix("view4_")
        if (
            item["manifest"] != sha(path / "manifest.json")
            or item["rights"] != sha(path / "lineage.json")
            or item["parent"] != sha(PACK / "manifest.json")
            or item["reviewed_uses"] != ["supervision"]
        ):
            raise ValueError("view")


def main():
    active()
    runtime()
    reg = read(REPORT / "lineage.json")
    g, m = verify_pack(SOURCES, PACK)
    for k in ("direct_v4", "view4_proof", "view4_action"):
        policy(reg, k, g, m)
    pairs = {
        key: pair(OUT / (key + "a"), OUT / (key + "b"))
        for key in ("v4", "green4", "views_", "historical_")
    }
    for name, path in [
        ("sources4", SOURCES / "receipt.json"),
        ("green4", PACK / "manifest.json"),
        ("views4", OUT / "views_a/receipt.json"),
    ]:
        if read(REPORT / "night" / (name + ".json")) != read(path):
            raise ValueError("publication " + name)
    census = green_verify.census(SOURCES, PACK)
    if census != read(REPORT / "night/verify4.json"):
        raise ValueError("census")
    blocked = 0
    for k, v in g["packs"].items():
        use = "pretraining" if k.startswith("dense") else "supervision"
        nodes = authorize(g["lineage"], v, use)
        for ancestor in nodes:
            try:
                authorize(g["lineage"], v, use, {ancestor})
            except ValueError:
                blocked += 1
            else:
                raise ValueError("revocation")
    root = OUT / "views_a"
    pins, decisions, chains = projection.population()
    pins.update(selection=sha(root / "decisions.json"), code=sha(Path(projection.__file__)))
    views, counts = projection.select(decisions, chains)
    note = read(root / "receipt.json")
    if (
        pins != note["receipts"]
        or counts != note["accounting"]
        or decisions != read(root / "decisions.json")
    ):
        raise ValueError("selection")
    expected = read(REPORT / "night/view_check.json")
    if (
        expected["parent"] != sha(root / "receipt.json")
        or expected["trained"]
        or expected["uses"]
        or any(expected[k] != v for k, v in binding().items())
        or set(views) != {"proof", "action"}
    ):
        raise ValueError("views")
    for name, rows in views.items():
        if (
            check_projection.data(root / name, name, rows, g, m, note["manifests"][name], pins)
            != expected["verified"][name]
        ):
            raise ValueError("layout")
    active()
    print(
        json.dumps(
            dict(
                **binding(),
                code=sha(Path(__file__)),
                manifest=census["manifest"],
                rows=census["rows"],
                labels=census["verified"]["labels"],
                paired_trees=pairs,
                rejected_revocations=blocked,
                views=sorted(views),
                trained=False,
                uses=[],
                release_approved=False
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
