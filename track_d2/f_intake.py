"""One-way export of immutable synthetic heads from a successful double replay."""

import json
from pathlib import Path
from .custody_run import Z, private, sha
from .frozen import guard
from track_f import pilot

PLAN = "46567c3f9cb8accfdda1f5d1fb6af101345c3ca3ab3dd4e2dbd39fa541c99908"
ROWS = "3900507f8f739e277b3fb88aa6e39da19f684d9e5e45e3590ade224ca83665ab"


def candidates():
    guard()
    pilot.guard()
    folder = private(pilot.WORK / PLAN)
    read = lambda f: json.loads(private(folder / f).read_bytes())
    design, report = read("plan.json"), read("receipt.json")
    if (
        sha(folder / "plan.json") != PLAN
        or report["plan"] != PLAN
        or report["rows"] != ROWS
    ):
        raise ValueError("plan")
    if design["generator"] != sha(Path(pilot.gen.__file__)):
        raise ValueError("generator")
    rows = [
        read(f"row{i}.json")
        for i in range(len(design["families"]))
        if (folder / f"row{i}.json").exists()
    ]
    if len(rows) != 34 or pilot.pin(pilot.encode(rows)) != ROWS:
        raise ValueError("cohort")
    for r in rows:
        if (
            r["split"] != "train"
            or design["families"][r["key"]] != "train"
            or r["outcomes"]["reference"] != "ok"
            or pilot.gen.render(r["key"]) != (r["head"], r["proof"])
        ):
            raise ValueError("candidate")
    return rows


def frame(row):
    return dict(
        head=row["head"],
        handle=pilot.pin(row["head"].encode()),
        binding=pilot.pin(pilot.encode(row)),
        family=pilot.pin(row["key"].encode()),
    )


if __name__ == "__main__":
    rows = candidates()
    print(
        pilot.write(
            private(Z / "accepted") / "synthetic.json", [frame(r) for r in rows]
        )
    )


def selected():
    rows = candidates()
    expected = {(x["handle"],x["binding"],x["family"],"proof_supervision")
                for x in map(frame,rows)}
    for suffix in ("a","b"):
        folder = private(Z/"work"/("fselect_"+suffix))
        receipt = private(folder/"receipt.json")
        if sha(receipt) != "02ecaba6d30376d74e5c04898216906682e9f28ee3eec8d3400390ecc5db3867":
            raise ValueError("receipt")
        path = private(folder/"additional49.json")
        if sha(path) != json.loads(receipt.read_bytes())["files"][path.name]:
            raise ValueError("subset")
        subset = json.loads(path.read_bytes())["rows"]
        if len(subset) != len(rows) or set(map(tuple,subset)) != expected:
            raise ValueError("subset drift")
    return rows
