#!/usr/bin/env python3
"""Track C data (reports/roadmap_tracks.md, H1/H2): from P2 tree dumps with log_fail, write one record per
tactic attempt: {file, decl, node, depth, goal, tac, logp, ok, msg|child_goal, on_path, solved} and print error-
category stats. Train split only (P2 pool). Truncated gzip members (files being written) are tolerated.
Usage: fail_extract.py OUT.jsonl.gz TREES.jsonl.gz [...]"""
import collections, gzip, json, re, sys, zlib


def records(path):
    """Yield JSON lines from a multi-member gzip that may still be growing."""
    d = zlib.decompressobj(31); buf = b""
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            data = chunk
            while data:
                buf += d.decompress(data)
                data = d.unused_data
                if d.eof:
                    d = zlib.decompressobj(31)
            *lines, buf = buf.split(b"\n")
            for l in lines:
                if l.strip():
                    yield json.loads(l)


def cat(msg):
    m = msg.lower()
    for k, pat in [("unknown_id", r"unknown (constant|identifier)"), ("type_mismatch", r"type mismatch"),
                   ("unsolved_goals", r"unsolved goals"), ("simp_fail", r"simp made no progress|simp failed"),
                   ("rw_fail", r"did not find instance of the pattern|motive is not type correct"),
                   ("linarith_fail", r"linarith failed"), ("timeout", r"timeout|deterministic|heartbeats"),
                   ("syntax", r"unexpected token|expected"), ("app_mismatch", r"application type mismatch"),
                   ("no_goals", r"no goals"), ("failed_synth", r"failed to synthesize")]:
        if re.search(pat, m):
            return k
    return "other"


def main():
    out, paths = sys.argv[1], sys.argv[2:]
    C = collections.Counter(); n_thm = n_ok = n_fail = n_other = 0
    with gzip.open(out, "wt") as fo:
        for p in paths:
            for t in records(p):
                n_thm += 1
                nodes = {n["id"]: n for n in t["nodes"]}
                path = set()
                if t.get("closer"):
                    i = t["closer"]["parent"]
                    while i is not None:
                        path.add(i); i = nodes[i]["parent"]
                base = {"file": t["file"], "decl": t["decl"], "solved": bool(t.get("closer"))}
                for n in t["nodes"]:
                    if n["parent"] is None:
                        continue
                    par = nodes[n["parent"]]
                    fo.write(json.dumps({**base, "node": n["parent"], "depth": par["depth"], "goal": par["goal"],
                                         "tac": n["tac"], "logp": n["logp"], "ok": True, "kind": "node", "child_goal": n["goal"], "t": n.get("t"), "seq": n.get("seq"),
                                         "on_path": n["id"] in path}) + "\n"); n_ok += 1
                for fl in t.get("fails", []):
                    par = nodes[fl["node"]]
                    fo.write(json.dumps({**base, "node": fl["node"], "depth": par["depth"], "goal": par["goal"],
                                         "tac": fl["tac"], "logp": fl["logp"], "ok": False, "msg": fl["msg"], "t": fl.get("t"), "seq": fl.get("seq"),
                                         "on_path": False}) + "\n"); n_fail += 1
                    C[cat(fl["msg"])] += 1
                for ot in t.get("others", []):       # dumps from 18 Dec 22:00 on: duplicate / incomplete calls
                    par = nodes[ot["node"]]
                    fo.write(json.dumps({**base, "node": ot["node"], "depth": par["depth"], "goal": par["goal"],
                                         "tac": ot["tac"], "logp": ot["logp"], "ok": True, "kind": ot["kind"],
                                         "child_goal": ot.get("goal"), "t": ot.get("t"), "seq": ot.get("seq"),
                                         "on_path": False}) + "\n"); n_other += 1
                if t.get("closer"):                  # the closing call (previously not extracted)
                    cl = t["closer"]; par = nodes[cl["parent"]]
                    fo.write(json.dumps({**base, "node": cl["parent"], "depth": par["depth"], "goal": par["goal"],
                                         "tac": cl["tac"], "logp": cl["logp"], "ok": True, "kind": "closer",
                                         "child_goal": "", "t": cl.get("t"), "seq": cl.get("seq"),
                                         "on_path": True}) + "\n"); n_ok += 1
    print(f"theorems {n_thm}, applicable {n_ok} (incl. closers), failed {n_fail}, other executed {n_other}")
    for k, v in C.most_common():
        print(f"  {k:15s} {v:8d} {100*v/max(n_fail,1):5.1f}%")


if __name__ == "__main__":
    main()
