"""Programme C v2 full pre-split census. No action, tokenizer or model grants."""

from collections import Counter
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

from ..cpu_budget import require, reserve
from ..custody_return import immutable
from . import trace_delivery as d, full_tree as f, sampler
from .limits import check, room
from .estimate import estimate

INTAKE = "d45411030031acefe922b5da3f5c80e4097e32b9b73bf545feeb34e3103d793e"


def position_profile(doc, text, profile):
    """Diagnose holds without admitting any recovered matches."""
    lines = text.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    for row in doc["tactics"]:
        tactic = row["tactic"]
        if len(tactic) > 192 or not tactic.strip() or not row["goals"].strip():
            continue
        i, col = row["line"] - 1, row["col"]
        if not (0 <= i < len(lines) and 0 <= col < len(lines[i])):
            profile["outside_line"] += 1
            continue
        at = starts[i] + col
        if text.startswith(tactic, at):
            continue
        if text.startswith(tactic.strip(), at):
            profile["outer_space"] += 1
        elif lines[i].encode()[col:].startswith(tactic.encode()):
            profile["byte_column_same_line"] += 1
        elif tactic in lines[i]:
            profile["elsewhere_same_line"] += 1
        elif " ".join(text[at : at + len(tactic) + 128].split()).startswith(
            " ".join(tactic.split())
        ):
            profile["whitespace_prefix"] += 1
        else:
            profile["other"] += 1


def collect():
    check()
    room(16 << 20)
    receipt = d.checked(d.STORE / "intake.json", 8192, INTAKE)
    intake = json.loads(receipt)
    require(
        intake["implementation"] == f.sha(Path(d.__file__))
        and intake["verifier"] == f.sha(Path(d.trace_intake.__file__))
    )
    data, sums = d.archive()
    tree = d.inventory()
    expected = {
        name: h
        for h, name in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    require(len(expected) == len(tree) == 8743)
    totals, prior, holds = Counter(), Counter(), Counter()
    pairs, parents = [], set()
    errors = previous_count = 0
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar, subprocess.Popen(
        ["git", "--no-replace-objects", "-C", str(f.SOURCE), "cat-file", "--batch"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as git:
        files = {m.name: m for m in tar}
        require(files.keys() == expected.keys())
        try:
            for i, (path, (oid, digest, old)) in enumerate(sorted(tree.items())):
                if i % 32 == 0:
                    check()
                name = "traces/" + path.replace("/", "__") + ".json.gz"
                payload = tar.extractfile(files[name]).read()
                require(sha256(payload).hexdigest() == expected[name])
                doc = json.loads(gzip.decompress(payload))
                require(doc["file"] == path)
                if doc["errors"]:
                    errors += len(doc["tactics"])
                    totals["trace_errors"] += 1
                    continue
                git.stdin.write((oid + "\n").encode())
                git.stdin.flush()
                got, kind, size = git.stdout.readline().decode().split()
                require(got == oid and kind == "blob" and 0 < int(size) < 32 << 20)
                raw = git.stdout.read(int(size))
                require(
                    sha256(raw).hexdigest() == digest and git.stdout.read(1) == b"\n"
                )
                counts = Counter()
                text = raw.decode()
                before = len(pairs)
                f.trace_file(doc, text, counts, pairs, parents)
                totals.update(counts)
                position_profile(doc, text, holds)
                if old:
                    require(expected[name] == old)
                    prior.update(counts)
                    previous_count += len(pairs) - before
                if i % 1000 == 0:
                    print("modules", i, flush=True)
        finally:
            git.stdin.close()
        require(git.wait() == 0)
    require(
        totals["steps"] + errors == intake["raw_actions"]
        and totals["trace_errors"] == intake["files_with_errors"]
    )
    require(
        totals["length_ok"]
        == len(pairs) + totals["position_hold"] + totals["lexical_hold"]
    )
    require(sum(holds.values()) == totals["position_hold"])
    baseline = json.loads((d.WORK / "tree-v2-1/inventory.json").read_bytes())
    require(
        previous_count == baseline["preliminary_pairs"]
        and prior
        == {k: v for k, v in baseline["counts"].items() if k != "source_bytes"}
    )
    check()
    pilot = sampler.measure(pairs)
    sizes = [v["micro8"] for v in pilot["seeds"].values()]
    cost = estimate(len(pairs), max(sizes) / (4 * len(pairs)))
    scenarios = {
        v["stage"]: [v["fit_gpu_h"], v["fit_wall_h"]["3"]]
        for v in cost["scenarios"]
        if v["expansions"] == 8 and v["fits"] in (6, 10, 12)
    }
    distinct = set(pairs)
    check()
    return dict(
        intake=INTAKE,
        handoff=d.HANDOFF,
        archive=d.ARCHIVE,
        checksums=d.REGISTER,
        mathlib=f.BASE,
        modules=len(tree),
        raw_actions=intake["raw_actions"],
        actions_in_error_files=errors,
        counts=totals,
        position_hold_diagnostics=holds,
        previous_count=previous_count,
        preliminary_occurrences=len(pairs),
        distinct_pairs=len(distinct),
        distinct_goals=len({g for g, t in pairs}),
        distinct_tactics=len({t for g, t in pairs}),
        declaration_locators=len(parents),
        payload_bytes=sum(len((g + t).encode()) for g, t in pairs),
        unique_pair_characters=sum(len(g) + len(t) for g, t in distinct),
        goal_characters=sum(len(g) for g, t in pairs),
        over_1200=sum(len(g) > 1200 for g, t in pairs),
        tactic_characters=sum(len(t) for g, t in pairs),
        eos=len(pairs),
        pilot_order=pilot,
        fit_gpu_hours_and_three_worker_wall=scenarios,
        implementation=f.sha(Path(__file__)),
        filter=f.sha(Path(f.__file__)),
        admitted=0,
        uses=[],
        training_authorization=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit() and os.environ["CUDA_VISIBLE_DEVICES"] == "")
    with reserve("pc_tracecensus" + label, 305, 2):
        check(305)
        result = collect()
        check()
        immutable(
            d.STORE / ("census-" + label + ".json"),
            (json.dumps(result, sort_keys=True, indent=2) + "\n").encode(),
        )
        print("complete", result["preliminary_occurrences"], result["distinct_pairs"])
