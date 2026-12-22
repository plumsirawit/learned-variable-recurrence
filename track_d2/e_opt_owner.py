"""Private offline audit matched to existing owner evidence. No admission channel."""
import json
from pathlib import Path
import resource

from .owner91 import ENGINE, PINS
from .native87 import guard, PRIVATE, sha, spec
from .shards import require


def run(lane, measure, stages):
    code = PRIVATE.parent / "lvr-track-e/track_e"
    require(all(sha(code / f) == digest for f, digest in (PINS | ENGINE).items()))
    from track_e import closure92 as closure
    from track_e import owner91 as w
    from track_e.digest_offer import pin, encode

    require(Path(w.__file__).resolve() == code / "owner91.py")
    project = spec(lane)["project"]
    with measure("ancestry"):
        saved = (code.parent / "reports/track_e" / f"owner91{lane}.json").read_bytes()
        require(pin(saved) == closure.PINS[lane])
        report = json.loads(saved)
        require(report["worker"] == sha(Path(w.__file__)) and not report["uses"])
        previous, ids = w.paired(PRIVATE, guard, project)
        root, built, inventory, _ = w.replay.library(PRIVATE, guard, project)
        require(inventory == previous["inventory"])
        folder = w.t.private(PRIVATE / ("owners-" + report["key"]))
        raw = w.t.read(folder, "owners-" + report["receipt"] + ".json")
        require(pin(raw) == report["receipt"])
        entries = json.loads(raw)
        # Stratify without reading names or consulting any screening metadata.
        paths = [next(p for p in sorted(entries) if len(entries[p]["ok"]) == n)
                 for n in (1, 2, 3)]
        tasks = {p: {} for p in paths}
        grants = {}
        for i in w.replay.GROUPS[project]:
            scope = w.link.SCOPES[i]
            rows, pair = w.link.linked(PRIVATE, guard, scope)
            require(pin(encode(pair)) == w.replay.PAIRS[i])
            grants[scope[0]] = pair
            for q, x, r, f, c, entry, state in rows:
                uid = q["example_id"]
                path = x["path"]
                if uid not in ids or path not in tasks:
                    continue
                ids.remove(uid)
                require(state == "lexical_pass" and built[path]["source"] == f["sha256"])
                require(x["name"] not in tasks[path] and not any(ch.isspace() for ch in x["name"]))
                tasks[path][x["name"]] = [pin(encode(q["type"])), sorted(x["axioms"]), uid]
        require(pin(encode(grants)) == previous["grants"])
        for p in paths:
            require(sorted(v[2] for v in tasks[p].values()) == entries[p]["ok"])

    def child_cpu():
        r = resource.getrusage(resource.RUSAGE_CHILDREN)
        return r.ru_utime + r.ru_stime

    def check(path, mode):
        guard()
        module = path[:-5].replace("/", ".")
        wanted = tasks[path]
        reference = entries[path]
        groups = [{k: wanted[k]} for k in sorted(wanted)] if mode == "single" else [wanted]
        good, size = [], 0
        for group in groups:
            guard()
            if mode == "cached":
                raw = w.t.read(folder, reference["output"])
            else:
                args = w.pr.command(PRIVATE, root / "library", project, path)
                args[args.index(str(w.pr.HARNESS))] = str(w.HARNESS)
                require(args[-1] == module and sha(w.HARNESS) == w.OWNER)
                result = w.pr.rr.call(args, "\n".join(sorted(group)).encode())
                guard()
                require(result is not None and result.returncode == 0 and not result.stderr)
                raw = result.stdout
            size += len(raw)
            rec = w.parse(raw, group, module, built)
            require(all(rec[k] == reference[k] for k in ("native", "imports")))
            require(rec["ok"] == sorted(v[2] for v in group.values()))
            if mode != "single":
                require(rec == reference)
            good.extend(rec["ok"])
        require(sorted(good) == reference["ok"])
        return size

    for mode in (("single", "batch") if lane == "g" else ("batch", "single")) + ("cached",):
        start = child_cpu()
        with measure(mode):
            size = sum(check(p, mode) for p in paths)
        stages[mode].update(child_cpu_s=round(child_cpu()-start, 6), evidence_B=size,
                            child_peak_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    return dict(modules=len(paths), identities=sum(map(len, tasks.values())), exact=True)
