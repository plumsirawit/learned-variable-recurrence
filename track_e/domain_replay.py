"""Verify only positive Mathlib draft declarations against assigned local source files."""

from collections import Counter, defaultdict
import os
from pathlib import Path
import sys

from . import digest_offer, evidence_join as ej, screen_subset
from .digest_offer import check, encode, pin
from .original import check_jobs, pinned
from .original_offer import lengths, clean_checked_original

REGISTER = "6051596115fc1e5245c2a14cf3e8e7f9fcce45910e7ee359f5d96212d254404b"
EVIDENCE = (
    ("g", 7, 2, "cac2c5647cacaaab6461ff07a0c5ad8e662c8271e826d77b3fa2fdd60b1e399c"),
    ("h", 8, 4, "513c770d6a7c4ed37ae3104bc32e4cd185688a39b3f7f817e693969b21d1f03b"),
)
MATH = "leanprover-community/mathlib4"


WAVES = "2fbc014094e0301af21b5bffad7a8062786c0eb1a0cfdbcc28928301f0441b44"
WAVE_DRAFT = "5b71889b400a8ec98179decc90cb15585cf1350b18903f519a66c862c355791d"
WAVE_EVIDENCE = [
    ["i", 9, 4, "8f538446cb320f8c76af6e8640d5b87b1cb738c87841dd05144da39d11bd275d"],
    ["j", 10, 4, "d3d34638f2007706ec3ccdb97bf1e028354f37e7778b447f4491c3f39005f184"],
    ["k", 11, 3, "009f6c3a5cb5dda48111809026a0da2a89849325f2d165be3d33f444b1e2905b"],
    ["l", 12, 3, "3051580dd0eb4989eb38f4ff9b80c91f5c4237b1b33d10d331ba59be87e67567"],
]
MID = "c12f117a989089adef32b15d9ccac48d51c639e34274c142783a1c3133bd4cf1"
MID_DRAFT = "73a84e0f3eb2bef9ee571268053f6002fd56bdb7e0cb2540f7ba16b52274047f"
MID_EVIDENCE = [("n", 14, 3, "9b69e7051e1205fbc04df81467104c55a329bc8e90ed81c3f1f82c1e974b1945")]
FRONT = "9a09aaca2602ee14f0112fb72d95b96be51255c6db3d7467168a363118fb6608"
FRONT_DRAFT = "0f797caf1340f1e5a4002be4e4ce2c8e1ffa6f7c9c170e37bcac2e4253858fbf"
FRONT_EVIDENCE = [
    ("o", 15, 2, "757ebe94f0a3e38b4923be891a4c274534a46c925bf1f2827a0ba5f014defc5b")
]
HORIZ = "c8d97705bbda670849afd4febf01c2ca47f18e6ffe34617408ed9760f5764822"
HORIZ_DRAFT = "d41ca8d4b7de6beaa5b240164277f004b6abc71fa08f9d0e40d35f6a641e17d1"
HORIZ_EVIDENCE = [
    ("q", 17, 6, "f7f8a47148b6574abbcbd91ab135d3a3037926e36debbabfd8d2be749e3cbc55")
]
PAR = "e3db3d9fff3c03437743decc4597359049079e00229b761f1ad9e79b9b233b51"
PAR_DRAFT = "78e3ed0235ff672c23a7aedd78158b799b2d405b0ad5771461f2fa20c3cdc502"
PAR_EVIDENCE = [
    ("r", 18, 6, "5880be685cbc6d5bb33876ef2f0222e8f9813e2cd4a754ee8eedcb4215956371")
]
WAVE_ALIASES = {
    **{f"{k}{i}": k + s for k in ("parnumbers", "parrings", "parlinear") for i, s in enumerate("ab")},
    **{f"horizlane{i}": "horizlane" + suffix for i, suffix in enumerate("abcdef")},
    "extralane5": "extralanef",
    "frontorder0": "frontordera",
    "frontorder1": "frontorderb",
    "wideorder0": "wideordera",
    "wideorder1": "wideorderb",
    "wideorder2": "wideorderc",
}


def sources(private, reg, evidence_files=EVIDENCE):
    cohorts = {}
    for folder, i, n, evidence in evidence_files:
        for c in ej.archive(
            private / ("evidence_" + folder), evidence, f"crosswalk{i}.json.xz", n
        ):
            check(c["batch"] not in cohorts and not c["context_only"])
            cohorts[c["batch"]] = c
    check(set(cohorts) == {v["offer"]["batch_id"] for v in reg.values()})
    return cohorts


def selected_rows(folder, private, slot, entry, cohort, seen):
    m = entry["offer"]
    check(
        m["staging_sha256"] == cohort["staging"]
        and m["projection_sha256"] == cohort["projection"]
        and m["batch_id"] == cohort["batch"]
    )
    chosen = screen_subset.load(folder, private / f"screening2/additional{slot}.json", entry)
    records = {
        r["handle"]: r
        for r in digest_offer.validate(m, (folder / "screen.jsonl.gz").read_bytes())
    }
    for q in cohort["strict"]:
        u = q["evidence"]["handle"]
        rec = records.pop(u)
        x, r, f = ej.match(q, rec, cohort)
        check(r["origin"] == MATH and r["revision"] == m["source_revisions"][MATH])
        if u not in chosen:
            continue
        check(chosen.pop(u) == ej.digest(q["evidence"]) and rec["structural"] not in seen)
        seen.add(rec["structural"])
        yield q, x, r, f
    check(not records and not chosen)


def run(base, private, accepted, manifest, vocab, dest, profile="domain"):
    profiles = {
        "parallel": (PAR, PAR_EVIDENCE, 43, "screening12.json"),
        "horizontal": (HORIZ, HORIZ_EVIDENCE, 37, "screening11.json"),
        "front": (FRONT, FRONT_EVIDENCE, 34, "screening9.json"),
        "domain": (REGISTER, EVIDENCE, 9, "screening5.json"),
        "wave": (WAVES, WAVE_EVIDENCE, 15, "screening6.json"),
        "mid": (MID, MID_EVIDENCE, 31, "screening8.json"),
    }
    check(profile in profiles)
    register, files, start, filename = profiles[profile]
    reg = pinned(Path(__file__).resolve().parents[1] / "reports/track_e" / filename, register)
    trusted = {p for p, _, _ in pinned(manifest, ej.FRONTIER)["inputs"]}
    root = base / "ready/runtime"
    license_pin = pin((root / "LICENSE").read_bytes())
    cohorts = sources(private, reg, files)
    seen = set()
    jobs = defaultdict(list)
    inventory = defaultdict(list)
    tally = defaultdict(Counter)
    for i, (label, entry) in enumerate(reg.items(), start):
        cohort = cohorts[entry["offer"]["batch_id"]]
        counts = tally[label]
        counts["selected"] = entry["retained"]
        for q, x, r, f in selected_rows(
            accepted / WAVE_ALIASES.get(label, label), private, i, entry, cohort, seen
        ):
            check(r["license"] == license_pin)
            path = ej.source_path(x["path"], MATH, {MATH: root}, trusted)
            if path is None:
                counts["outside_frontier"] += 1
                continue
            raw = ej.read_source(path)
            kind = ej.reconstruct(q, x, r, f, raw, [])
            counts[kind] += 1
            jobs[path].append(q)
            a, b = x["offsets"]
            mid = q["row"]["syntax"]["assignment"][1]
            inventory[label].append(
                (
                    dict(
                        example_id=q["example_id"],
                        input_lean=raw[a:mid].decode(),
                        target_lean=raw[mid:b].decode(),
                    ),
                    None,
                    None,
                )
            )
    check(len(seen) == sum(e["retained"] for e in reg.values()))
    work = []
    for path, rows in sorted(jobs.items()):
        rows.sort(key=lambda q: q["row"]["syntax"]["proof"][1])
        work.append((ej.read_source(path), rows, None, None, None))
    receipt = dest / "receipt.json"
    if not receipt.exists():
        check_jobs(
            base,
            private,
            dest,
            work,
            dict(register=register, frontier=ej.FRONTIER, profile=profile + "-draft", uses=[]),
        )
    if profile in ("mid", "front", "horizontal", "parallel"):
        from .original import REPLAY

        audit = pinned(
            receipt,
            {"mid": MID_DRAFT, "front": FRONT_DRAFT, "horizontal": HORIZ_DRAFT, "parallel": PAR_DRAFT}[profile],
        )
        check(
            audit["tool"] == REPLAY
            and audit["profile"] == profile + "-draft"
            and audit["uses"] == []
        )
        check(not audit["differences"] and audit["modules"] == {"ok": len(work)})
    elif profile == "wave":
        from .original import REPLAY

        audit = pinned(receipt, WAVE_DRAFT)
        check(
            audit["tool"] == REPLAY and audit["profile"] == "wave-draft" and audit["uses"] == []
        )
    else:
        audit = pinned(
            receipt, "7a0a0e7c4ea51df983a0ef3bcd6c926b6e6698c1de8e75ed76f57968838da0c4"
        )
    ids = set(pinned(dest / "ids.json", audit["ids"]))
    check(
        audit["register"] == register
        and audit["frontier"] == ej.FRONTIER
        and len(ids) == len(seen) == audit["count"]
    )
    labels = {e["example_id"]: "draft" for group in inventory.values() for e, _, _ in group}
    check(ids <= labels.keys() and len(labels) == sum(map(len, inventory.values())))
    labels.update(dict.fromkeys(ids, "verified"))
    # Recheck the operator syntax only after authenticated local AST replay.
    filtered = {}
    for label, group in inventory.items():
        verdicts = {
            e["example_id"]: (
                "clean"
                if e["example_id"] in ids
                and all(
                    clean_checked_original(e[k], label) for k in ("input_lean", "target_lean")
                )
                else ("lexical_hold" if e["example_id"] in ids else "replay_hold")
            )
            for e, _, _ in group
        }
        filtered[label] = lengths(group, verdicts, vocab)
    result = dict(
        register=register,
        evidence=[e[-1] for e in files],
        replay=pin(receipt.read_bytes()),
        selection=tally,
        inventory={k: lengths(v, labels, vocab) for k, v in inventory.items()},
        uses=[],
        admitted=0,
        release=False,
    )
    target = dest / "result.json"
    if not target.exists():
        with target.open("xb") as f:
            f.write(encode(result))
    check(target.read_bytes() == encode(result))
    post = dest / "filter.json"
    data = encode(dict(parent=pin(target.read_bytes()), inventory=filtered, uses=[], admitted=0))
    if not post.exists():
        with post.open("xb") as f:
            f.write(data)
    check(post.read_bytes() == data)


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:7]), *sys.argv[7:])
