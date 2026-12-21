"""Positive files only. Identify potential model attribution for contextual review."""

from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata

from .corpus import sha
from .f2_data import F, evidence
from .f2_scan import read
from .frontier import digest, MANIFEST, inputs
from .night import active, BASE, OUT
from .release_audit import write

# Include model names that are common mathematical or personal names.
NAMES = (
    "openai anthropic claude opus sonnet haiku copilot codex deepseek qwen gemini "
    "llm llms grok chatgpt aristotle harmonic googledeepmind deepmind mistral goedel "
    "kimi kimina leandojo leandex proofpilot mathstral llama gemma deepseekprover "
    "leanstral minif2f alphaproof gpt ollama chatglm"
).split()
SCAN = re.compile(
    r"(?<![^\W_])(?:" + "|".join(NAMES) + r"|gpt[ .-]?\d+[.\d]*[a-z]?|chat[ -]gpt|"
    r"ai|artificial intelligence|language model|"
    r"(?:machine|model|llm|ai|computer)[ _-](?:generated|assisted|written)|"
    r"(?:generated|assisted|written|formalized|proved) (?:by|using|with) (?:an? )?(?:bot|model|machine))"
    r"(?![^\W_])",
    re.I,
)


def signals(text):
    return [
        (i, m[0].lower(), digest(line))
        for i, line in enumerate(text.splitlines(), 1)
        for m in SCAN.finditer(unicodedata.normalize("NFKC", line))
    ]


def inspect(dest):
    active()
    path = BASE / "attribution.json"
    if sha(path) != evidence("rights")["register"]:
        raise ValueError("unrecognized register")
    docs = json.loads(path.read_bytes())
    pins = inputs(MANIFEST)
    counts = Counter()
    reviews = {}
    for i, (p, oid, _) in enumerate(pins):
        if p not in docs:
            continue
        active()
        doc = read(F / "input" / f"{i:04}.json", pins)
        r = docs[p]
        if r["oid"] != oid or r["source_sha256"] != digest(doc["raw"]):
            raise ValueError("file drift")
        hits = signals(doc["raw"])
        counts.update(t for _, t, _ in hits)
        reviews[p] = dict(oid=oid, index=i, decision=r["decision"], hits=hits)
    if len(reviews) != 2900:
        raise ValueError("missing file")
    report = dict(
        register=sha(path),
        checker=sha(Path(__file__)),
        files=len(reviews),
        flagged=sum(bool(v["hits"]) for v in reviews.values()),
        hits=counts,
        review=write(dest, reviews),
        uses=[],
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] not in (["signals1"], ["signals2"]):
        raise ValueError("bounds")
    inspect(OUT / (sys.argv[1] + ".json"))
