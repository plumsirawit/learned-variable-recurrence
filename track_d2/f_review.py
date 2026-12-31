"""Read-only join of frozen synthetic receipts. No scoring, generation or model use."""

from collections import Counter
from pathlib import Path
import json
from tokenizers import Tokenizer
from track_f import compact, pilot
from .f_intake import PLAN, ROWS, selected
from .f2_data import formal
from .custody_run import private, sha
from .shards import require

COMPACT = "d1062a3c936970099e271cfc6149bbd7ae4ac226b5644e846d8e1813090fa5c4"
EXTRA = "aa1de0e805c3c2a788c8ecc480022e27f4a49a7377c4a5f985f71c20e480baf0"


def review():
    pilot.guard()
    pilot.runtime()
    folder = private(pilot.WORK)
    for path, digest in [
        (folder / "compact.json", COMPACT),
        (folder / "controls.json", EXTRA),
        (pilot.VOCAB, pilot.TOKENIZER),
    ]:
        require(sha(private(path)) == digest)
    compacted = json.loads((folder / "compact.json").read_bytes())
    extra = json.loads((folder / "controls.json").read_bytes())
    require(compacted["parent"] == ROWS and not compacted["uses"])
    old = {
        h for i, h in enumerate(extra["heads"]) if "ok" in extra["outcomes"][6 * i : 6 * i + 6]
    }
    tok = Tokenizer.from_file(str(pilot.VOCAB))
    all_rows = selected()
    result = []
    groups = {}
    seen = set()
    for original, alt in zip(all_rows, compacted["results"], strict=True):
        key = original["key"]
        require(alt["key"] == key and alt["status"][0] == "ok")
        require(compact.shorten(key, original["proof"]) == alt["proof"])
        if alt["solved"] or original["head"] in old:
            continue
        prompt = "theorem candidate " + original["head"]
        proof = alt["proof"]
        require(formal(prompt) and formal(proof) and formal(prompt + proof))
        ids = []
        for text in (prompt, proof):
            seq = tok.encode(text, add_special_tokens=False).ids
            require(tok.decode(seq, skip_special_tokens=False) == text)
            ids.append(seq)
        require(len(ids[0]) + len(ids[1]) + 3 <= 2048 and prompt not in seen)
        seen.add(prompt)
        result.append(
            [pilot.pin(key.encode()), pilot.pin((prompt + proof).encode()), prompt, proof]
        )
        stats = groups.setdefault(key.split("/")[0], Counter())
        stats.update(
            dict(
                records=1,
                input=len(ids[0]),
                answer=len(ids[1]),
                previous_answer=len(
                    tok.encode(original["proof"], add_special_tokens=False).ids
                ),
            )
        )
    return result, dict(
        plan=PLAN,
        rows=ROWS,
        compact=COMPACT,
        controls=EXTRA,
        tokenizer=pilot.TOKENIZER,
        review=sha(Path(__file__)),
        projection=pilot.pin(pilot.encode(result)),
        groups=groups,
        distinct_answers=len({r[3] for r in result}),
        candidate_only=True,
        teacher=None,
        release=False,
        training_authorization=False,
        uses=[],
    )


if __name__ == "__main__":
    print(json.dumps(review()[1], sort_keys=True, indent=2))
