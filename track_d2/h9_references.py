"""Candidate-only origin labels for previously logged references. No protected input."""
import json
import os
import sys
from pathlib import Path

from .cpu_budget import reserve
from .h9_audit import sources
from .native87 import guard, sha, PRIVATE
from .shards import require
from .custody_run import Z, private, run


def positions(dest):
    from track_e import link88, paired90
    from track_e.evidence_join import digest
    from track_e.digest_offer import validate, encode

    code = PRIVATE.parent / "lvr-track-e"
    require(Path(link88.__file__).resolve() == code / "track_e/link88.py")
    wave = code / "reports/track_e/paired93.json"
    require(sha(wave) == "723daf49029c8bb4b13ab42b1aec9a45f5fa882dfa746707f204ac939f708fc3")
    scopes = [*link88.SCOPES, *paired90.SCOPES, json.loads(wave.read_bytes())["scope"]]
    require(len(scopes) == 8)
    count = 0
    with dest.open("xb") as f:
        for label, number, _, register, packet, _, _ in scopes:
            guard()
            reg = code / "reports/track_e" / f"screening{number}.json"
            require(sha(reg) == register)
            entry = json.loads(reg.read_bytes())[label]
            folder, pins = link88.w.packet(PRIVATE, packet, guard)
            name = f"e-evidence-20261222-{label}-01"
            c, = link88.ej.archive(folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
            batch = folder / c["batch"]
            require(sha(batch / "manifest.json") == entry["manifest"])
            records = validate(entry["offer"], link88.t.read(batch, "screen.jsonl.gz"))
            mapping = {q["evidence"]["handle"]: q for q in c["strict"]}
            require(len(records) == len(mapping) == len(c["strict"]))
            for rec in records:
                q = mapping.pop(rec["handle"])
                ev, row = q["evidence"], q["row"]
                x = row["local_receipt"]
                require(digest(ev) == rec["binding"] and digest(row) == ev["member"])
                require(digest([x["refs"], x["proof"], x["axioms"]]) == ev["dependencies"])
                require(digest(x["name"]) == rec["name_hash"])
                refs = set(map(digest, x["refs"]))
                proof = set(map(digest, x["proof"]))
                require(sorted(refs | proof) == rec["dependencies"])
                # Intake preserves this order, with the declaration name in slot zero.
                tags = "".join("B" if n in refs and n in proof else "S" if n in refs else "P"
                               for n in rec["dependencies"])
                f.write(encode([rec["handle"], rec["binding"], tags]) + b"\n")
                count += 1
            require(not mapping)
    require(count == 10789)
    guard()


if __name__ == "__main__":
    os.umask(0o077)
    name, = sys.argv[1:]
    require(name.startswith("h9refs") and name[6:].isdigit())
    with reserve("eo_" + name, 120, 2):
        labels = sources()
        positions(private(Z / "accepted") / name)
        run("reference_review", name, *labels)
        guard()
        event = json.loads(private(Z / "audit" / (name + ".end")).read_bytes())
        result = private(Z / "work" / name / "receipt.json")
        require(not event["exit"] and event["receipt"] == sha(result))
        print(json.loads(result.read_bytes())["aggregate"])
