"""Verify four frozen projections before opening the validation cohort to screening."""
import json
import os
from .cpu_budget import reserve
from .native87 import guard, PRIVATE, sha
from .custody_run import Z, private
from .custody_return import immutable
from .shards import require

PACKETS = (
    "9ec9c5580ede5c3b1a8d96b840954c37b01db2eeb6c4f09378a789e1a4e62383",
    "97e696026268abe37af9e4528827b7095b2083123b46789e15e5dd517f8329eb",
    "dc437ad123d7fa5fe89d4b22b613d7d3ca76c6f60dcc6e0584ab11ae75cd0de8",
    "3b93f90991f31bde3b76c1a593667bb77cd5cba0fc3fad3c06e0e1f6e5f21a9c",
)
LABELS = tuple("infogeometryexpansion" + str(i) for i in range(4))
SOURCE = {"nickgou-nuke/info-geometry-lean":"fe24e350b08fdea04f74c0748ef9fd9417c47529"}


def preflight():
    from track_e import release_wave, digest_offer, evidence_join as ej
    from track_e.evidence_join import digest
    seen = set()
    for i,(label,pin) in enumerate(zip(LABELS,PACKETS,strict=True)):
        guard()
        folder, pins = release_wave.packet(PRIVATE,pin,guard)
        evidence = f"e-evidence-20261222-{label}-01"
        name = f"e-screen-{label}-20261222-01"
        manifest = pins[name+"/manifest.json"]
        summary = digest_offer.receive(folder/name,manifest)
        m = json.loads((folder/name/"manifest.json").read_bytes())
        require(m["source_revisions"] == SOURCE and m["roles"] == {"proof_supervision":1269+(i==0)})
        require(m["producer_commit"] == "036b81eb21d728de8673c221416942d8d3e04c2e")
        c, = ej.archive(folder/evidence,pins[evidence+"/manifest.json"],"crosswalk.json.xz",1)
        require(c["batch"] == name and c["staging"] == m["staging_sha256"]
                and c["projection"] == m["projection_sha256"] and not c["context_only"])
        records = digest_offer.validate(m,(folder/name/"screen.jsonl.gz").read_bytes())
        by_id = {v["handle"]:v for v in records}
        reviews = c["source_reviews"]
        for key,r in reviews.items():
            require(key == digest(r) and {r["origin"]:r["revision"]} == SOURCE)
            require(not r["uses"] and r["teacher"] is None and r["project"] == "InfoGeometry")
        for q in c["strict"]:
            ev, row = q["evidence"], q["row"]
            x = row["local_receipt"]
            r = reviews[row["parent"]]
            rec = by_id.pop(ev["handle"])
            require(digest(ev) == rec["binding"] and digest(row) == ev["member"])
            require(ev["source"] == row["parent"] and ej.receipt(q) == q["receipt_sha256"])
            require(digest(x["name"]) == rec["name_hash"] and x["revision"] == r["revision"])
            require(x["stable"] and x["compiled"] and x["paired"] and set(x["axioms"]) <= ej.AXIOMS)
            require(digest([x["refs"],x["proof"],x["axioms"]]) == ev["dependencies"])
            require(sorted(set(map(digest,x["refs"]+x["proof"]))) == rec["dependencies"])
            require(digest(q["type"]) == row["compiled_keys"]["tagged"] == rec["structural"])
            require(rec["family"] == ev["family"] == digest(["exact-class",c["staging"],rec["structural"]]))
            require(ev["features"] == digest(dict(statement=rec["surface"], structural=rec["structural"],
                                                  windows=rec["windows"], subtrees=rec["subtrees"])))
            require(rec["structural"] not in seen)
            seen.add(rec["structural"])
        require(not by_id)
        guard()
        dest = private(Z / "accepted") / label
        dest.mkdir(mode=0o700, exist_ok=True)
        private(dest)
        for file in ("manifest.json","screen.jsonl.gz"):
            immutable(dest/file,(folder/name/file).read_bytes())
        require(digest_offer.receive(dest,manifest) == summary)
        print(label, manifest, summary["binding"], flush=True)
    require(len(seen) == 5077)
    guard()


if __name__ == "__main__":
    os.umask(0o077)
    with reserve("eo_igreview",145,2):
        preflight()
