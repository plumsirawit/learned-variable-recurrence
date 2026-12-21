"""Private v6 coverage accounting. No new inputs to the student or tokenizer."""

from collections import Counter, defaultdict
import json
from pathlib import Path
from . import current_actions as ca
from .amended import load, R
from .corpus import sha
from .f2_data import compact, strategy
from .f2_overlap import coverage
from .night import active, OUT
from .projection import traces, actions
from .release import stamp
from .value_verify import confirm, CURRENT


def main():
    p = OUT / "syntax_a"
    tree, m = confirm(p)
    parents, texts, changed = ca.source()
    link, old = traces()
    added = ca.new()
    obs = load(OUT / "replay6.json")
    if (
        obs["source"] != sha(Path(ca.__file__))
        or obs["base"] != sha(OUT / "actions5.json")
        or obs["manifest"] != CURRENT
        or obs["extra"] != sha(OUT / "syntax_trace_c/receipt.json")
        or obs["matched"] != sha(OUT / "extension_actions.json")
        or changed & old.keys()
        or not added.keys() <= changed
    ):
        raise ValueError("observations")
    tasks = ca.extra_tasks(added)
    if obs["order"] != stamp([t[0] for t in tasks]) or load(OUT / "extension_actions.json") != [
        dict(parent=t[0], status="matched", events=t[-1]) for t in tasks
    ]:
        raise ValueError("prefix")
    chains = old | added
    topics = defaultdict(Counter)
    totals = Counter()
    seen = set()
    answers = Counter()
    repeated = Counter()
    syntax = Counter()
    finishes = Counter()
    pdir = p / "packed"
    for name in ("dense", "sft"):
        data = (pdir / (name + ".bin")).read_bytes()
        for line in (pdir / (name + ".idx")).read_text().splitlines():
            _, k, u, pos, n, *loss = line.split()
            group = parents[u]["path"].split("/")[1]
            area = topics[group]
            area[k] += 1
            start = int(pos)
            end = start + int(n)
            if name == "dense":
                raw = data[2 * start : 2 * (end - 1)]
                area["dense_content"] += len(raw) // 2
                area["recurring"] += coverage(raw, seen)
            else:
                area[k + "_answer"] += int(loss[0]) - 1
                if k != "whole":
                    continue
                raw = data[2 * (end - int(loss[0]) + 1) : 2 * end]
                answers[raw] += 1
                right = 0
                for j in range(0, len(raw) - 63, 2):
                    if raw[j : j + 64] in seen:
                        repeated["in_dense"] += (j + 64 - max(right, j)) // 2
                        right = j + 64
                x, y = texts[u]
                if strategy(y) == "term":
                    area["term"] += 1
                else:
                    area["tactic"] += 1
                if u in chains:
                    steps = chains[u]["steps"]
                    actions(x, y, chains[u])
                    area["complete"] += 1
                    area["events"] += len(steps)
                    if len(steps) > 1:
                        area["multi"] += 1
                        area["multi_events"] += len(steps)
                    syntax[stamp([s["kind"] for s in steps])] += 1
                    finishes[compact(steps[-1]["action"])] += 1
    active()
    for a in topics.values():
        totals.update(a)
    prior = load(R / "night/actions5.json")
    checks = load(R / "night/syntax6.json")["checks"]["verified"]
    if (
        any(
            totals[k] != checks[k]
            for k in ("whole", "source", "definition", "segment", "recurring")
        )
        or totals["multi"] != prior["parents"] + obs["extra_parents"]
        or totals["multi_events"] != prior["events"] + obs["extra_actions"]
        or totals["whole_answer"] != m["channels"]["whole"]["answer"]
        or totals["dense_content"] != m["dense_content"]
        or totals["segment_answer"] != m["channels"]["segment"]["answer"]
    ):
        raise ValueError("scope")
    del seen
    repeated.update(
        exact_whole=len(answers),
        largest_group=max(answers.values()),
        exact_redundant=sum((v - 1) * len(k) // 2 for k, v in answers.items()),
        syntax_sequences=len(syntax),
        largest_sequence=max(syntax.values()),
        final_actions=len(finishes),
    )
    seen = set()
    with (pdir / "sft.idx").open() as f:
        for line in f:
            _, k, u, pos, n, loss = line.split()
            if k == "whole":
                end = int(pos) + int(n)
                repeated["in_earlier_windows"] += coverage(
                    data[2 * (end - int(loss) + 1) : 2 * end], seen
                )
    print(
        json.dumps(
            dict(
                tree=tree,
                manifest=CURRENT,
                chain=link,
                actions=sha(OUT / "replay6.json"),
                code=sha(Path(__file__)),
                totals=totals,
                reuse=repeated,
                topics=topics,
                uses=[],
                training_authorization=False,
                release_approved=False,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
