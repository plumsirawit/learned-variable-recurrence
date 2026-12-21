"""Text-only primary upstream survey. No upstream Lean, commands or imports are run."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import re
import unicodedata


from .acquire import X
from .bpe import E, tokenizer
from .corpus import batches, sha, EMAIL
from .frontier import check, digest

DIR = X / "survey2"
DECL = re.compile(r"(?m)^[ \t]*(?:theorem|lemma)\s+([\w.']+)(?=\s|[:({])")
BY = re.compile(r":=\s*by\b")
BLOCK = re.compile(
    r"(?i)putnam|mini[._ -]?f2f|proofnet|aimo[._ -]?test|mathd_(?:algebra|numbertheory)|olympiad|\b(?:imo|amc|aime|usamo|imojp|isabelle|imo_shortlist)(?:\W|_|\d)|sorryAx|run_tac|native_decide|#eval|\baxiom\b|\bunsafe\b|\badmit\b|cryptanalysis|\x00|\ufffd"
)
ADMIT = re.compile(r"\bsorry\b")
FENCE = re.compile(r"^```(?:lean4?|Lean4?)[ \t]*\r?\n(.*?)^```[ \t]*\r?$", re.M | re.S)


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).split())


def header(s):
    decls = list(DECL.finditer(s))
    if len(decls) != 1:
        return
    d = decls[0]
    end = BY.search(s, d.end())
    if not end or s[end.end() :].strip() not in ("", "sorry") or ":=" in s[d.end() : end.start()]:
        return
    goal = s[d.end() : end.start()].strip()
    if not goal or ADMIT.search(goal):
        return
    return norm(goal), s[d.start() : end.start()].strip(), s[d.start() : end.end()].strip()


def aligned(src, proof):
    decls = list(DECL.finditer(proof))
    if len(decls) == 1:
        d = decls[0]
        end = BY.search(proof, d.end())
        if end and src.split() == proof[d.start() : end.end()].split():
            return proof[end.end() :].strip()


def unpack(key, r):
    if key == "SFT_dataset_v2":
        msgs = r["messages"]
        if not msgs or msgs[0]["role"] != "user" or msgs[-1]["role"] != "assistant":
            return "", []
        prompt = re.findall(r"```lean4?\s*\n(.*?)```", msgs[0]["content"], re.S)
        return (prompt[0] if len(prompt) == 1 else ""), [
            ("model", x) for x in FENCE.findall(msgs[-1]["content"])
        ]
    if key == "NuminaMath-LEAN":
        proofs = [
            (
                "human",
                (
                    r["formal_ground_truth"]
                    if r["author"] == "human" and r["ground_truth_type"] == "complete"
                    else ""
                ),
            ),
            ("model", r["formal_proof"]),
        ]
    elif key == "Lean-Workbook":
        proofs = (
            [("trace", r.get("tactic"))]
            if "tactic" in r
            else [("script", a) for a in r.get("proof") or []]
        )
    else:
        proofs = []
    return r.get("formal_statement") or "", proofs


def scan(path, key, c):
    import pyarrow.parquet as pq
    if path.suffix == ".json":
        rows = json.loads(path.read_bytes())
    else:
        rows = (
            r for b in pq.ParquetFile(path).iter_batches(2048, use_threads=False) for r in b.to_pylist()
        )
    for i, r in enumerate(rows):
        c["raw"] += 1
        if i % 10000 == 0:
            check()
        text = json.dumps(r, ensure_ascii=False)
        if len(text) > 100000 or BLOCK.search(text) or ("@" in text and EMAIL.search(text)):
            c["markers_or_size"] += 1
            continue
        if key == "gsm8k":
            q = r["question"].strip()
            yield digest(norm(q)), i, q, "worked", r["answer"].strip()
            continue
        s, proofs = unpack(key, r)
        info = header(s)
        if not info:
            c["unsupported"] += 1
            continue
        goal, h, src = info
        solutions = {}
        for kind, p in proofs:
            if p and not ADMIT.search(p):
                ans = p.strip() if kind in ("script", "trace") else aligned(src, p)
                if ans and len(ans) < 30000 and not BLOCK.search(ans):
                    solutions.setdefault(norm(ans), (kind, ans))
        c["headers"] += 1
        if len(solutions) > 1 and key == "SFT_dataset_v2":
            c["ambiguous"] += 1
            solutions.clear()
        uid = digest(goal)
        yield uid, i, h, "", ""
        for kind, ans in solutions.values():
            yield uid, i, "", kind, ans


def part(item):
    check()
    idx, r = item
    key = r["source"].split("/")[1]
    path = X / key / r["path"]
    if sha(path) != r["sha"]:
        raise ValueError("object drift")
    if key not in ("SFT_dataset_v2", "Lean-Workbook"):
        orig = next(
            rec
            for rec in map(json.loads, (E / "survey_initial.jsonl").read_text().splitlines())
            if rec["idx"] == idx
        )
        file = X / "survey" / f"{idx:02}.idx"
        if file.exists():
            if sha(file) != orig["sha"]:
                raise ValueError("survey drift")
            (DIR / file.name).hardlink_to(file)
            return orig
    c = Counter()
    tok = tokenizer()
    out = DIR / f"{idx:02}.idx"
    with out.open("x") as f:
        for b in batches(scan(path, key, c), 512):
            strings = [h or ans for uid, i, h, k, ans in b]
            for (uid, i, h, k, ans), enc in zip(b, tok.encode_batch_fast(strings), strict=True):
                # GSM-8K holds out the answer from the question count.
                size = len(enc.ids)
                if k == "worked":
                    print(uid, i, "statement", uid, size, file=f)
                    size = len(tok.encode(ans).ids)
                print(uid, i, k or "statement", digest(norm(ans)) if ans else uid, size, file=f)
    return dict(key=key, idx=idx, counts=c, sha=sha(out))


def main():
    check()
    DIR.mkdir(mode=0o700)
    items = [
        (i, r)
        for i, r in enumerate(map(json.loads, (E / "acquire.jsonl").read_text().splitlines()))
        if r["path"].endswith((".json", ".parquet"))
    ]
    with ProcessPoolExecutor(9) as pool:
        for result in pool.map(part, items):
            print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
