"""Report observable diversity, without equating different strings with new strategies."""

from collections import Counter, defaultdict
import json
import re
from .f2_bpe import records
from .frontier import check, digest, NAME
from .f2_data import compact


def main():
    check()
    actions = defaultdict(list)
    whole = {}
    keys = Counter()
    segments = 0
    dense_goals = set()
    active = set()
    for kind, uid, x, y in records():
        if kind == "whole":
            if uid in whole:
                raise ValueError("duplicate parent")
            keys[compact(x[NAME.match(x).end(1) :])] += 1
            whole[uid] = (x, y)
        if kind == "segment":
            if x + y != "".join(whole[uid]) or not whole[uid][1].endswith(y):
                raise ValueError("orphaned continuation")
            segments += 1
        if kind == "state":
            dense_goals.add(digest(x))
        if kind == "action":
            m = re.search(r"[\w'.]+", y)
            actions[uid].append(m[0] if m else "_")
            active.add(digest(x))
    if not set(actions) <= set(whole) or active & dense_goals:
        raise ValueError("crossing")
    tactics = Counter(tuple(a) for a in actions.values())
    length = Counter(
        "one" if len(a) == 1 else "two_to_five" if len(a) <= 5 else "six_plus" for a in actions.values()
    )
    print(
        json.dumps(
            dict(
                whole=len(whole),
                exact_bodies=len({y for x, y in whole.values()}),
                dense_states=len(dense_goals),
                sft_states=len(active),
                action_roots=len(actions),
                action_lengths=length,
                ordered_head_patterns=len(tactics),
                largest_pattern=max(tactics.values()),
                segments_reconstructed=segments,
                multiple_proofs_per_statement=sum(n > 1 for n in keys.values()),
            )
        )
    )


if __name__ == "__main__":
    main()
