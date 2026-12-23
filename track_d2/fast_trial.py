"""Single-core isolated native vs interpreted checks on frozen nonstudent inputs."""

import json
import os
from pathlib import Path
import resource
import sys
import time
from .cpu_budget import reserve
from .native87 import PRIVATE, guard, sha
from .shards import require
from .e_opt import OUT, measure, STAGES, group
from .custody_return import immutable
from track_e import replay88 as r, project_replay as pr, prepare87, transport as t
from track_e.digest_offer import pin, encode

PLAN = "02a37523e9cf635bfe7c7dd37c0d35a153c64c00ba1141ce3ce6cdd53f184659"
BUILD = "9cc5abccf4bb102211dde0fc2e88f0efa2e1996f76abcdc769fb4d1770d95d7d"


def call(binary, root, project, path, payload):
    guard()
    args = pr.command(PRIVATE, root / "library", project, path)
    if binary is not None:
        # Preserve all mounts, limits and environment variables, replacing
        # just the interpreter invocation with the same compiled main.
        stop = args.index("/rt/bin/lean", args.index("LEAN_PATH"))
        module = args[-1]
        require(
            args[stop + 1 :]
            == ["-j1", *r.b.FLAGS[project], "-s8192", "--run", "/Replay.lean", module]
        )
        args = args[:stop] + ["/rt/bin/fast", module]
        at = args.index("--proc")
        args[at:at] = ["--ro-bind", str(binary), "/rt/bin/fast"]
    result = pr.rr.call(args, payload)
    guard()
    require(result is not None)
    return result


def controls(binary, root):
    project = "DifferentialGeometry"
    path = project + "/Fast.lean"
    data = []
    for kind in ("valid", "wrong_name", "shift", "placeholder", "missing_import"):
        name = "Wrong" if kind == "wrong_name" else "probe"
        src = (
            ("import FastMissingImport\n" if kind == "missing_import" else "")
            + "theorem probe (n : Nat) : n = n := by "
            + ("sorry" if kind == "placeholder" else "rfl")
        )
        stop = len(src) - (kind == "shift")
        payload = f"{stop} {name}".encode() + b"\0" + src.encode()
        out = call(binary, root, project, path, payload)
        rows = [v for v in out.stdout.splitlines() if v.startswith(b"CHECKED ")]
        if kind == "missing_import":
            require(out.returncode != 0 and not rows)
        else:
            require(
                out.returncode == 0
                and not out.stderr
                and out.stdout.endswith(b"COMPLETE\n")
            )
            require(len(rows) == int(kind == "valid"))
        data.append([kind, out.returncode, pin(out.stdout)])
    return data


def usage():
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.monotonic(), time.process_time(), c.ru_utime + c.ru_stime


NOTE = (
    b"/Replay.lean:65:11: warning: missing doc string for public def main\n\n"
    b"Note: This linter can be disabled with `set_option linter.missingDocs false`\n"
)


def evidence(stdout, project, native):
    if project == "Nyll" and not native:
        require(stdout.startswith(NOTE))
        return stdout[len(NOTE) :]
    return stdout


def arm(rows, roots, binaries, native):
    initial, _ = group()
    original = []
    start = usage()
    outcomes = []
    ids = set()
    attempts = requests = unsupported = errors = 0
    for row in rows:
        project = row["project"]
        root, source = roots[project]
        guard()
        raw = t.read(source, row["source"])
        require(pin(raw) == row["source"])
        wanted = {q[0][-1]: tuple(q) for q in row["wanted"]}
        attempts += row["attempts"]
        requests += len(wanted)
        if not wanted:
            unsupported += 1
            outcomes.append(["header", row["source"]])
            continue
        req = (
            "\n".join(f"{k} {v[1]}" for k, v in sorted(wanted.items())).encode()
            + b"\0"
            + raw[: max(wanted)]
        )
        out = call(
            binaries[project] if native else None, root, project, row["path"], req
        )
        original.append(pin(out.stdout))
        proof = evidence(out.stdout, project, native)
        ok = []
        if out.returncode or out.stderr or not out.stdout.endswith(b"COMPLETE\n"):
            errors += 1
        else:
            ok = pr.rr.compare(out.stdout, wanted)
        require(ids.isdisjoint(ok))
        ids.update(ok)
        outcomes.append([pin(req), out.returncode, pin(proof), pin(out.stderr), ok])
    wall, parent, child = [round(x - y, 6) for x, y in zip(usage(), start)]
    return dict(
        native=native,
        raw_stdout=pin(encode(original)),
        group_cpu_s=(group()[0] - initial) / 1e6,
        group_peak_to_date_B=group()[1],
        wall_s=wall,
        wrapper_cpu_s=round(parent + child, 6),
        child_cpu_s=child,
        child_peak_to_date_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        attempts=attempts,
        requests=requests,
        unresolved=attempts - len(ids),
        unsupported_files=unsupported,
        errors=errors,
        matches=len(ids),
        identities=pin(encode(sorted(ids))),
        outputs=pin(encode(outcomes)),
    )


LINK = "7e36f1b5359d599fe36e524d39fbdbf2792e34df5d0f07bd25d685486546d8a1"


def inputs():
    require(sha(OUT / "fast_link.json") == LINK)
    link = json.loads((OUT / "fast_link.json").read_bytes())
    require(
        link["build"] == BUILD
        and link["linker"] == sha(Path(__file__).with_name("fast_link.py"))
    )
    require(sha(OUT / "fast_build.json") == BUILD)
    info = json.loads((OUT / "fast_build.json").read_bytes())
    require(info["harness"] == pr.HARNESS_DIGEST == sha(pr.HARNESS))
    require(info["builder"] == sha(Path(__file__).with_name("fast_build.py")))
    folder = t.private(PRIVATE / "fast23")
    raw = t.read(folder, "modules.json")
    require(pin(raw) == PLAN)
    rows = json.loads(raw)
    bins = {}
    for project in r.GROUPS:
        entry = info["binaries"][project]
        binary = folder / "linked" / project
        require(
            binary.is_file()
            and binary.resolve() == binary
            and sha(binary) == link["binaries"][project]
        )
        require(entry["options"] == r.b.FLAGS[project])
        bins[project] = binary
    return rows, bins


def setup(rows):
    roots = {}
    for project in r.GROUPS:
        guard()
        root, built, inventory, origin = r.library(PRIVATE, guard, project)
        for row in rows:
            if row["project"] == project:
                require(
                    inventory["token"] == row["token"]
                    and inventory["matched_inventory"] == row["inventory"]
                )
                require(built[row["path"]]["source"] == row["source"])
        roots[project] = (root, origin)
    return roots


def trial(mode):
    first, _ = group()
    begin = usage()
    require(mode in ("dev", "validation"))
    with measure("setup"):
        rows, binaries = inputs()
        rows = [v for v in rows if v["role"] == mode]
        require(len(rows) == (4 if mode == "dev" else 8))
        roots = setup(rows)
    with measure("controls"):
        project = "DifferentialGeometry"
        a = controls(None, roots[project][0])
        b = controls(binaries[project], roots[project][0])
        require(a == b)
    trials = []
    for i in range(1 if mode == "dev" else 2):
        pair = []
        for native in [False, True] if i == 0 else [True, False]:
            doc = arm(rows, roots, binaries, native)
            print(
                i,
                native,
                doc["group_cpu_s"],
                doc["errors"],
                doc["matches"],
                flush=True,
            )
            pair.append(doc)
        require(
            all(
                pair[0][k] == pair[1][k]
                for k in (
                    "outputs",
                    "identities",
                    "matches",
                    "unsupported_files",
                    "errors",
                    "requests",
                    "attempts",
                )
            )
        )
        require(not pair[0]["errors"] and pair[0]["matches"] > 0)
        trials.append(pair)
        rows.reverse()
    with measure("readback"):
        require(inputs()[1] == binaries and setup(rows) == roots)
    wall, parent, child = [round(x - y, 6) for x, y in zip(usage(), begin)]
    return dict(
        mode=mode,
        group_cpu_s=(group()[0] - first) / 1e6,
        group_peak_B=group()[1],
        plan=PLAN,
        build=BUILD,
        link=LINK,
        implementation=sha(Path(__file__)),
        controls=pin(encode(a)),
        trials=trials,
        stages=STAGES,
        wall_s=wall,
        wrapper_cpu_s=parent + child,
        child_cpu_s=child,
        admitted=0,
        uses=[],
        training_authorization=False,
    )


if __name__ == "__main__":
    mode, attempt = sys.argv[1:]
    require(
        attempt.isdigit()
        and mode in ("dev", "validation")
        and len(os.sched_getaffinity(0)) == 1
    )
    with reserve("eo_fast" + mode + attempt, 385, 1):
        guard()
        report = trial(mode)
        guard()
        immutable(
            OUT / ("fast_" + mode + ".json"),
            (json.dumps(report, sort_keys=True, indent=2) + "\n").encode(),
        )
