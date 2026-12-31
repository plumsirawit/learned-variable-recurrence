"""Report current formal coverage with explicit overlap denominators."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from .corpus import sha
from .f2_data import strategy, compact
from .f2_overlap import coverage
from .release_v4 import project, CANONICAL
from .initial import roster
from .night import OUT, active
from .policy_v4 import verify_pack, PACK, SOURCES, binding
from .projection import traces
from .release import stamp
from .release_audit import write


def main(label):
    active()
    if label not in {"supply4c", "supply4d"}:
        raise ValueError("scope")
    _, meta = verify_pack(SOURCES, PACK)
    typed, targets = CANONICAL, project()
    chain, items = roster()
    link, paths = traces()
    if link != chain:
        raise ValueError("chains")
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    topic = defaultdict(Counter)
    totals = Counter()
    seen = set()
    dense = set()
    wp = []
    proof = set()
    base = PACK / "packed"
    for mode in ("dense", "sft"):
        data = (base / (mode + ".bin")).read_bytes()
        for line in (base / (mode + ".idx")).read_text().splitlines():
            _, kind, u, pos, n, *extra = line.split()
            area = parents[u]["path"].split("/")[1]
            st = topic[area]
            st[kind] += 1
            a, b = int(pos), int(pos) + int(n)
            if mode == "dense":
                if extra or kind not in {"definition", "source"}:
                    raise ValueError("channel")
                content = data[2 * a : 2 * (b - 1)]
                totals["recurring_dense"] += coverage(content, seen)
                st["dense_content"] += len(content) // 2
                if kind == "source":
                    dense.add(targets[u])
            else:
                labels = int(extra[0])
                st[kind + "_answer"] += labels - 1
                if kind == "whole":
                    proof.add(targets[u])
                    wp.append(data[2 * (b - labels + 1) : 2 * b])
                elif kind != "segment":
                    raise ValueError("channel")
    for c in topic.values():
        totals.update(c)
    if (
        totals["recurring_dense"] != 60174
        or totals["dense_content"] != meta["dense_content"]
        or totals["whole_answer"] != sum(map(len, wp)) // 2
        or totals["whole_answer"] != 236692
        or totals["segment_answer"] != 77465
    ):
        raise ValueError("accounting")
    active()
    # Freeze the dense window set. Do not add earlier proof windows to this statistic.
    repeated = Counter()
    for raw in wp:
        right = 0
        for j in range(0, len(raw) - 63, 2):
            if raw[j : j + 64] in seen:
                repeated["answer_positions_in_dense_32"] += (j + 64 - max(right, j)) // 2
                right = j + 64
    del seen
    seen = set()
    repeated["answer_positions_recurring_32"] = sum(coverage(raw, seen) for raw in wp)
    body = Counter()
    heads = Counter()
    kinds = Counter()
    endings = Counter()
    with (SOURCES / "direct.jsonl").open() as f:
        for k, u, x, y in map(json.loads, f):
            if k == "whole":
                body[compact(y)] += 1
                heads[strategy(y)] += 1
                if u in items:
                    steps = paths[u]["steps"]
                    kinds[stamp([s["kind"] for s in steps])] += 1
                    endings[compact(steps[-1]["action"])] += 1
                    topic[parents[u]["path"].split("/")[1]]["chain"] += 1
    if totals["whole"] != len(wp) or sum(kinds.values()) != len(items):
        raise ValueError("scope")
    encoded = Counter(wp)
    result = dict(
        **binding(),
        manifest=sha(PACK / "manifest.json"),
        typed=typed,
        chain=chain,
        code=sha(Path(__file__)),
        uses=[],
        release_approved=False,
        totals=totals,
        topics=topic,
        types=dict(dense=len(dense), supervision=len(proof), overlap=len(dense & proof)),
        overlap=repeated,
        whole=dict(
            exact_answers=len(encoded),
            largest_exact_group=max(encoded.values()),
            normalized_answers=len(body),
            first_tactic_or_term_buckets=len(heads),
            term=heads["term"],
            tactic=totals["whole"] - heads["term"],
            exact_repeated_positions=sum((n - 1) * len(k) // 2 for k, n in encoded.items()),
            exact_repeated_occurrences=sum(n - 1 for n in encoded.values()),
            chains=sum(kinds.values()),
            ordered_syntax_patterns=len(kinds),
            largest_pattern=max(kinds.values()),
            normalized_final_actions=len(endings),
        )
    )
    active()
    write(OUT / (label + ".json"), result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
