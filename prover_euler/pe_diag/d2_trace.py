"""C1 diagnosis D2 tracer (private outputs). Runs the LVR-FormalMath extraction recipe (REPRODUCE.md of the pinned
v0.4 dataset = v0.3.2 bytes): an instrumented copy of REPL 7cd717a built by prepare_repl.py for one profile, one REPL
process per file with {"path": FILE, "allTactics": true}, rows via prepare_repl.rows(), and the pairs rule
(original flag, tactic slice present, no null goal). Goals are Meta.ppGoal strings, exactly as in training.
Usage: d2_trace.py PREPARE_DIR REPO IREPL_BIN FILES.txt OUT.jsonl [--sel SELECTED.json] [--procs N] [--timeout S]
FILES.txt: repository-relative paths, one per line. With --sel, only pairs whose start line lies inside a selected
declaration's range are kept (tagged with the declaration). Per-file CPU time is recorded for the cost guard."""
import argparse, json, multiprocessing as mp, os, resource, subprocess, sys, time
ap = argparse.ArgumentParser()
ap.add_argument("prep"); ap.add_argument("repo"); ap.add_argument("irepl"); ap.add_argument("files"); ap.add_argument("out")
ap.add_argument("--sel"); ap.add_argument("--procs", type=int, default=4); ap.add_argument("--timeout", type=int, default=1200)
A = ap.parse_args()
sys.path.insert(0, A.prep)
import prepare_repl  # noqa: E402

SEL = {}
if A.sel:
    for d in json.load(open(A.sel))["decls"]:
        SEL.setdefault(d["file"], []).append(d)

def work(rel):
    src = os.path.join(A.repo, rel)
    b = open(src, "rb").read()
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN); t0 = time.time()
    try:
        p = subprocess.run(["lake", "env", A.irepl], input=json.dumps({"path": src, "allTactics": True}) + "\n\n",
                           capture_output=True, text=True, cwd=A.repo, timeout=A.timeout)
        doc = json.loads(p.stdout.strip().split("\n\n")[0])
        status = "ok"
    except subprocess.TimeoutExpired:
        doc, status = None, "timeout"
    except Exception as e:  # noqa: BLE001
        doc, status = None, f"error:{type(e).__name__}"
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)
    rec = {"file": rel, "status": status, "wall_s": round(time.time() - t0, 1), "cpu_s": round(cpu, 1), "pairs": []}
    if doc is None:
        return rec
    errs = [m for m in doc.get("messages", []) if m.get("severity") == "error"]
    rec["n_error_msgs"] = len(errs)
    decls = SEL.get(rel)
    for row in prepare_repl.rows(b, doc):
        i, g, a, pos, endpos, orig, kind = row[:7]
        if not (orig is True and a is not None and isinstance(g, list) and all(x is not None for x in g)):
            continue
        line = pos["line"]
        tag = None
        if decls is not None:
            tag = next((d["name"] for d in decls if d["l"] <= line <= d["el"]), None)
            if tag is None:
                continue
        rec["pairs"].append({"ord": i, "goals": g, "tactic": a, "line": line, "decl": tag})
    return rec

files = [l.strip() for l in open(A.files) if l.strip()]
t0 = time.time(); n_pairs = 0; cpu = 0.0; st = {}
with open(A.out, "w", encoding="utf-8") as f, mp.Pool(A.procs) as pool:
    os.chmod(A.out, 0o600)
    for rec in pool.imap_unordered(work, files):
        f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
        n_pairs += len(rec["pairs"]); cpu += rec["cpu_s"]; st[rec["status"]] = st.get(rec["status"], 0) + 1
print(json.dumps({"trace_done": True, "files": len(files), "status": st, "pairs": n_pairs,
                  "cpu_core_h": round(cpu / 3600, 3), "wall_s": round(time.time() - t0, 1)}), flush=True)
