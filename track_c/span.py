"""C00S. Cross-check original first assignments against Lean's outer theorem syntax."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from gate import launch
from prefix import HEAD, ASSIGN, MODULE, dump, patch, sha, stopped, training
from site_guard import flags

IMPORT = "\npublic meta import ProofSpan"
KNOWN = {
    "Mathlib/CategoryTheory/MorphismProperty/OverAdjunction.lean": [149, 323],
    "Mathlib/Analysis/Analytic/Linear.lean": [40],
    "Mathlib/Order/Nucleus.lean": [239],
    "Mathlib/Algebra/Order/Hom/Monoid.lean": [185],
    "Mathlib/RingTheory/Bialgebra/GroupLike.lean": [35],
}


def positions(text, sites, shift):
    """Use UTF-8 byte positions, with the same import shift as the compiler input."""
    result = {}
    for m in HEAD.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        if line not in sites:
            continue
        assert sites[line] == m[1]
        start = text.index(":=", m.end())
        by = ASSIGN.match(text, start).end() - 2
        result[line] = tuple(len(text[:i].encode()) + shift for i in (m.start(1), start, by))
    assert result.keys() == sites.keys()
    return result


def compare(text, sites, shift, log):
    rows = defaultdict(list)
    for s in log.splitlines():
        if s.startswith("SPAN "):
            row = json.loads(s[5:])
            rows[row["id"]].append(row)
    status = {}
    for line, (ident, assign, by) in positions(text, sites, shift).items():
        hits = rows[ident]
        if not hits:
            label = "missing"
        elif len(hits) != 1:
            label = "ambiguous"
        elif hits[0]["kind"].endswith(".whereStructInst"):
            label = "structure"
        elif hits[0]["assign"] is None or hits[0]["body"] is None:
            label = "no_position"
        elif hits[0]["assign"] != assign:
            label = "different_assignment"
        elif not hits[0]["direct"] or hits[0]["body"] != by:
            label = "other_body"
        else:
            label = "direct"
        status[line] = label
    return status


def sample(root, folder):
    strata = defaultdict(list)
    tasks = json.loads((folder / "manifest.json").read_text())[4:]
    for rel, n, digest in tasks:
        assert training(rel)
        text = (root / rel).read_text()
        assert sha(text) == digest
        sites = patch(text)[1]
        assert len(sites) == n
        group = "known" if rel in KNOWN else "flagged" if flags(text, sites) else "unflagged"
        strata[group].append(rel)
    for group in ("known", "flagged", "unflagged"):
        names = sorted(strata[group], key=lambda x: sha("C00S" + x))
        if group != "known":
            assert len(names) >= 10
            names = names[:10]
        for name in names:
            yield group, name


def run(root, out, folders):
    files, known = {}, {}
    totals = defaultdict(Counter)
    for folder in folders:
        for group, rel in sample(root, folder):
            if stopped():
                raise InterruptedError
            assert rel not in files
            text = (root / rel).read_text()
            offset = MODULE.search(text).end()
            src = text[:offset] + IMPORT + text[offset:]
            log = out / (sha(rel) + ".log")
            code, elapsed = launch(out, rel, src, log, "span")
            sites = patch(text)[1]
            flagged = flags(text, sites)
            if code:
                labels = dict.fromkeys(sites, "compile")
            else:
                labels = compare(text, sites, len(IMPORT.encode()), log.read_text())
            for line, label in labels.items():
                totals["flagged" if line in flagged else "retained"][label] += 1
                if line in KNOWN.get(rel, []):
                    known[f"{rel}:{line}"] = label
            files[rel] = [folder.name.split("-")[0], group, code, elapsed, labels]
            print(rel, group, code, dict(Counter(labels.values())), flush=True)
    summary = dict(files=len(files), compiled=sum(x[2] == 0 for x in files.values()),
                   sites=totals, known=known, elapsed_s=sum(x[3] for x in files.values()))
    summary["known_detected"] = (len(known) == sum(map(len, KNOWN.values())) and
                                 all(x in ("structure", "different_assignment") for x in known.values()))
    dump(out / "sites.json", files)
    print(summary)
    return summary


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture = Path("SpanFixture.lean").read_text()
        rows = compare(fixture, patch(fixture)[1], 0, Path("fixture.log").read_text())
        assert rows == {4:"direct", 5:"different_assignment", 7:"structure", 10:"direct"}, rows
    else:
        summary = run(Path(sys.argv[1]), Path(sys.argv[2]), list(map(Path, sys.argv[4:])))
        dump(Path(sys.argv[3]), summary)
