"""D3 parse share I/O. prep: collect the 8 sample texts per state from every d3 score file into one hex-encoded
input for parse_check.lean (+ an index). collect: map the 0/1 results back to per-state parse shares.
Usage: d3_parse_io.py prep SCOREDIR IN.txt INDEX.json | collect IN_INDEX.json RESULTS.txt OUT.json"""
import json, os, sys
if sys.argv[1] == "prep":
    sd, inp, ix = sys.argv[2:5]; index = []
    with open(inp, "w", encoding="utf-8") as f:
        for fn in sorted(os.listdir(sd)):
            if fn.startswith("d3_") and fn.endswith(".jsonl"):
                key = fn[:-6]; n = 0
                for l in open(os.path.join(sd, fn), encoding="utf-8"):
                    for t in json.loads(l)["texts"]:
                        f.write(t.encode("utf-8").hex() + "\n")
                    n += 1
                index.append([key, n])
    json.dump(index, open(ix, "w")); print(json.dumps({"files": len(index), "states": sum(n for _, n in index)}))
else:
    ix, res, outp = sys.argv[2:5]; v = [int(x) for x in open(res)]; out = {}; k = 0
    for key, n in json.load(open(ix)):
        out[key] = [sum(v[k + 8 * i:k + 8 * i + 8]) / 8 for i in range(n)]; k += 8 * n
    assert k == len(v); json.dump(out, open(outp, "w")); print(json.dumps({"parsed_total": sum(v), "texts": len(v)}))
