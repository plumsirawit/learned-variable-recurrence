"""Bind historical statuses to exact snapshot, task and environment. Read-only tar spans."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import io
import json
import re

from .bpe import E, tokenizer
from .history import H
from .candidates import BLOCK, ADMIT, DECL, header, norm
from .corpus import sha, batches, EMAIL
from .frontier import check, digest

TACTICS = {
    "ring",
    "norm_num",
    "linarith",
    "nlinarith",
    "omega",
    "positivity",
    "rfl",
    "simp",
    "ring_nf",
    "decide",
}
SCALAR = re.compile(r"[a-z₀-₉0-9'ℝℚℤℕ \t\n()+*/=⟨⟩<>≤≥≠∧∨↔→{},:^\-]+")


def restricted(goal, body):
    if not body.startswith("by ") or body[3:] not in TACTICS:
        return False
    return bool(
        0 < len(goal) <= 480
        and SCALAR.fullmatch(goal)
        and not re.search(r"[a-z][₀-₉0-9']*[a-z]|[0-9]{8}|--|/-|-/|:=|\^\s*\d{3}", goal)
    )


def tables(meta):
    import pyarrow.parquet as pq
    p = H / meta["file"]
    if sha(p) != meta["sha"] or sha(H / (p.name + ".idx")) != meta["index"]:
        raise ValueError("archive identity")
    expected = (
        "internlm/Lean-Workbook" if p.name.startswith("lean") else "project-numina/NuminaMath-LEAN"
    )
    originals = {
        r["path"]: r["sha"]
        for r in map(json.loads, (E / "acquire.jsonl").read_text().splitlines())
        if r["source"] == expected
    }
    data = {}
    envs = {}
    with p.open("rb") as f, (H / (p.name + ".idx")).open() as idx:
        for line in idx:
            if not any(
                k in line for k in ("/corpus/canonical/", "/corpus/environments/", "/corpus/snapshots/")
            ):
                continue
            path, off, n = json.loads(line)
            key = path.split("/")[-1]
            if n > 150_000_000:
                raise ValueError("unexpected table")
            f.seek(off)
            raw = f.read(n)
            if "/original/" in path:
                if sha256(raw).hexdigest() != originals.pop(path.split("/original/")[1]):
                    raise ValueError("upstream conflict")
            elif "/environments/" in path and key.endswith(".json"):
                e = json.loads(raw)
                if e.get("resolved"):
                    envs[key[:-5]] = e["toolchain"]
            elif key in ("problems.parquet", "proofs.parquet", "provenance.parquet"):
                data[key.split(".")[0]] = pq.ParquetFile(io.BytesIO(raw)).read(use_threads=False)
    if originals:
        raise ValueError("missing source")
    return data, envs


def scan(meta):
    check()
    data, envs = tables(meta)
    tok = tokenizer()
    (source,) = data["provenance"].to_pylist()
    if not source["license_refs"]:
        raise ValueError("missing attribution")
    problems = {r["id"]: r for r in data["problems"].to_pylist()}
    proofs = data["proofs"].to_pylist()
    status = Counter()
    eligible = Counter()
    chosen = defaultdict(set)
    parents = set()
    clean = set()
    seen = set()
    selected = H / (meta["file"] + ".scalar2")
    idx = H / (meta["file"] + ".labels2")

    def retained(f):
        for r in sorted(proofs, key=lambda r: r["id"]):
            parent = problems[r["problem_id"]]
            state = r["verification_status"]
            status[state] += 1
            if state == "valid":
                parents.add(parent["id"])
            if parent["environment_id"] not in envs or not all(
                ref["source_id"] == source["id"] for ref in parent["source_refs"] + r["source_refs"]
            ):
                eligible["unbound"] += 1
                continue
            s = parent["formal_statement"]
            body = r["formal_proof"].strip()
            text = s + " " + (parent["informal_statement"] or "") + " " + body
            if (
                not body
                or len(text) > 40000
                or BLOCK.search(text)
                or ADMIT.search(body)
                or ("@" in text and EMAIL.search(text))
            ):
                continue
            parsed = header(s)
            if not parsed:
                continue
            goal, h, src = parsed
            uid = digest(goal)
            normalized = norm(body)
            # NFKC keys can collapse ℤ and Z. Never reconstruct Lean from those keys.
            literal = " ".join(h[DECL.match(h).end() :].split())
            tactic = " ".join(body.split())
            if (
                state in ("valid", "invalid")
                and uid not in chosen[state]
                and len(chosen[state]) < 32
                and restricted(literal, tactic)
            ):
                print(json.dumps([state, r["id"], literal, tactic]), file=f)
                chosen[state].add(uid)
            if state != "valid" or (uid, normalized) in seen:
                continue
            seen.add((uid, normalized))
            clean.add(uid)
            yield r["id"], uid, h, body

    with selected.open("x") as f, idx.open("x") as out:
        for batch in batches(retained(f), 256):
            check()
            enc = tok.encode_batch_fast([s for _, _, h, body in batch for s in (h, body)])
            for (proof, uid, h, b), x, y in zip(batch, enc[::2], enc[1::2], strict=True):
                n, m = len(x.ids), len(y.ids)
                print(proof, uid, n, m, file=out)
                eligible.update(
                    labels=1,
                    body=m,
                    header=n,
                    fit2048=int(n + m + 2 <= 2048),
                    fit4096=int(n + m + 2 <= 4096),
                )
    return dict(
        file=meta["file"],
        env=envs,
        problems=len(problems),
        proofs=len(proofs),
        status=status,
        valid_problems=len(parents),
        screened_problems=len(clean),
        screened=eligible,
        candidates={k: len(v) for k, v in chosen.items()},
        scalar=sha(selected),
        index=sha(idx),
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        for r in pool.map(scan, map(json.loads, (E / "history.jsonl").read_text().splitlines())):
            print(json.dumps(r), flush=True)
