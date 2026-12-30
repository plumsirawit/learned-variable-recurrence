"""Statement elaboration census (recipe Addendum 4 item 4): elaborate every panel statement file as-is (proof left as
`sorry`) with `lake env lean` inside a given Lean project, and classify the outcome.

  python3 -I pe_elab_census.py PANEL FILES_DIR PROJECT TOOLCHAIN_BIN OUT_JSONL [--rewrite-imports] [--jobs N]

--rewrite-imports: for running miniF2F statements in a plain Mathlib project. A line `import MiniF2F...` becomes
`import Mathlib`; Mathlib imports are kept. The number of rewritten files is reported.
Per-item outcomes go to OUT_JSONL (mode 600, private). Stdout carries aggregates only.
"""
import argparse, collections, concurrent.futures as cf, json, os, re, subprocess, tempfile

ap = argparse.ArgumentParser()
ap.add_argument("panel"); ap.add_argument("files_dir"); ap.add_argument("project"); ap.add_argument("tc_bin")
ap.add_argument("out"); ap.add_argument("--rewrite-imports", action="store_true")
ap.add_argument("--jobs", type=int, default=8); ap.add_argument("--timeout", type=int, default=600)
A = ap.parse_args()

files = sorted(os.path.relpath(os.path.join(r, f), A.files_dir)
               for r, _, fs in os.walk(A.files_dir) for f in fs if f.endswith(".lean"))
env = dict(os.environ, PATH=A.tc_bin + ":" + os.environ["PATH"], ELAN_HOME="/nonexistent")
tmpd = tempfile.mkdtemp(prefix="census_", dir=os.environ.get("TMPDIR", "/tmp"))
rewritten = 0


def classify(out):
    errs = [l for l in out.splitlines() if ": error" in l or l.startswith("error")]
    if not errs:
        return "ok", 0
    t = "\n".join(errs)
    # Lean 4.37 capitalises some messages ("Unknown constant") and tags errors as error(lean.<kind>): match case-blind.
    if re.search(r"unknown (identifier|constant|namespace)|unknown declaration|lean\.unknownIdentifier", t, re.I): c = "unknown_name"
    elif re.search(r"unknown module|object file .* does not exist|file not found", t): c = "import"
    elif re.search(r"lean\.synthInstanceFailed|failed to synthesize", t, re.I): c = "synth_instance"
    elif re.search(r"type mismatch|function expected|invalid field|lean\.invalidField", t, re.I): c = "type_or_field"
    elif re.search(r"unexpected token|expected '|unexpected identifier|expected term|expected command", t): c = "parse"
    elif re.search(r"\(deterministic\) timeout|maxHeartbeats|maximum recursion", t): c = "timeout_heartbeats"
    else: c = "elab_other"
    return c, len(errs)


def run(rel):
    global rewritten
    src = open(os.path.join(A.files_dir, rel)).read()
    if A.rewrite_imports:
        new = re.sub(r"(?m)^import MiniF2F\S*\s*$", "import Mathlib", src)
        if new != src:
            rewritten += 1
        src = new
    path = os.path.join(tmpd, rel.replace("/", "__"))
    open(path, "w").write(src)
    try:
        p = subprocess.run(["lake", "env", "lean", path], cwd=A.project, env=env, capture_output=True, text=True,
                           timeout=A.timeout)
        outp = p.stdout + p.stderr
        cat, n = classify(outp)
        if cat == "ok" and p.returncode != 0: cat = "elab_other"
        if cat == "ok" and not re.search(r"declaration uses ['`]sorry", outp): cat = "ok_no_sorry_warning"
    except subprocess.TimeoutExpired:
        cat, n, outp = "timeout_wall", 0, ""
    return {"panel": A.panel, "rel": rel, "cat": cat, "n_err": n, "has_import": bool(re.search(r"(?m)^import ", src)),
            "out_head": outp[:600]}


with cf.ThreadPoolExecutor(A.jobs) as ex:
    res = list(ex.map(run, files))
fd = os.open(A.out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
cnt = collections.Counter(r["cat"] for r in res)
print("CENSUS", json.dumps({"panel": A.panel, "n": len(res), "imports_rewritten": rewritten,
                            "files_with_import": sum(r["has_import"] for r in res), **dict(sorted(cnt.items()))}))
