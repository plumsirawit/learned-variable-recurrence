"""Fixed F03 controls. No teacher or feedback inputs."""

from . import pilot
from concurrent.futures import ThreadPoolExecutor

EXTRA = (
    "rfl",
    "assumption",
    "simp",
    "omega",
    "intros <;> grind",
    "induction xs generalizing z <;> simp_all <;> split <;> simp_all",
)


def attempt(pair):
    head, tactic = pair
    status = pilot.replay(head, " by " + tactic)
    if status == "ok":
        pilot.require(pilot.replay(head, " by " + tactic) == "ok")
    return status


def run(rows):
    # Preregister a stable head-only prefix from each stratum, before neural sampling.
    def group(g):
        return sorted(
            [
                r
                for r in rows
                if r["key"].startswith(g + "/")
                and all(r["outcomes"][c] == "rejected" for c in pilot.CONTROLS)
            ],
            key=lambda r: pilot.pin(r["head"].encode()),
        )[:8]

    sets = [group("adj"), group("fold")]
    heads = [r["head"] for group_rows in sets for r in group_rows]
    pilot.require(len(heads) == 16)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(attempt, [(head, t) for head in heads for t in EXTRA]))
    keep = []
    for i, head in enumerate(heads):
        outcomes = results[i * len(EXTRA) : (i + 1) * len(EXTRA)]
        if all(o == "rejected" for o in outcomes):
            keep.append(head)
    print("solves", results.count("ok"), "eligible", len(keep))
    pilot.write(
        pilot.WORK / "controls.json",
        dict(heads=heads, outcomes=results, tactics=EXTRA, uses=[]),
    )
    panel = [h for g in (heads[:8], heads[8:]) for h in [x for x in g if x in keep][:4]]
    print("panel", len(panel), pilot.write(pilot.WORK / "panel.json", panel))
