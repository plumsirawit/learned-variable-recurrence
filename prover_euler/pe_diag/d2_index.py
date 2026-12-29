"""Index of the v0.3.2 pairs occurrences aligned with rows.jsonl (private): file, ordinal, identity, split per row.
Checks alignment (goals and tactic equal to rows.jsonl) and the identity rule
sha256(json.dumps([goals, tactic], ensure_ascii=False, separators=(",", ":"))) on every row.
Usage: d2_index.py PQREAD_DIR PAIRS_DIR ROWS.jsonl OUT.jsonl.gz"""
import gzip, hashlib, json, os, sys
sys.path.insert(0, sys.argv[1])
from pqread import iter_rows  # noqa: E402
pairs_dir, rows_p, out_p = sys.argv[2:5]
files = sorted(f for f in os.listdir(pairs_dir) if f.endswith(".parquet"))
n = bad_align = bad_id = 0
with open(rows_p, encoding="utf-8") as rows, gzip.open(out_p, "wt", encoding="utf-8") as out:
    for f in files:
        for r in iter_rows(os.path.join(pairs_dir, f)):
            j = json.loads(next(rows))
            goals = r["goals"] or []; tac = r["tactic"]
            if j["g"] != goals or j["t"] != (tac if tac is not None else ""):
                bad_align += 1
            ident = hashlib.sha256(json.dumps([goals, tac], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
            if ident != r["identity"]:
                bad_id += 1
            out.write(json.dumps({"f": r["file"], "o": r["ordinal"], "id": r["identity"], "s": r["lvr_historical_split"]}) + "\n")
            n += 1
os.chmod(out_p, 0o600)
print(json.dumps({"index_rows": n, "misaligned": bad_align, "identity_mismatch": bad_id}))
