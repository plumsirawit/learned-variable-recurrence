"""Reproduce the bundle's miniF2F roster digests in the Euler-built environment.

Runs the bundle's build_targets.build() UNMODIFIED, overriding only its module-level
path globals (PANELS, OUTDIR), then compares against manifests/run_manifest.json:
roster_sha256 (write_manifest formula), lake_manifest_sha256, repo head, n_files, and the
target-list JSONL sha256. Prints aggregates/booleans only.
Usage: python3 -I pe_roster_check.py BUNDLE_DIR MINIF2F_REPO OUTDIR
"""
import hashlib, json, os, subprocess, sys

bundle, repo, outdir = sys.argv[1:4]
sys.path.insert(0, os.path.join(bundle, "code/evaldev"))
import build_targets as bt  # noqa: E402

man = json.load(open(os.path.join(bundle, "manifests/run_manifest.json")))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
bt.PANELS = {p: (repo, os.path.join(repo, "MiniF2F", p.split("_")[1])) for p in ("miniF2F_Valid", "miniF2F_Test")}
bt.OUTDIR = outdir
summary = bt.build()
head = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
allok = True
for p, (r, d) in bt.PANELS.items():
    files = sorted(f for f in os.listdir(d) if f.endswith(".lean"))
    rec, tl = man["panels"][p], man["target_lists"][p]
    got = {"repo_head": head, "n_files": len(files),
           "roster_sha256": hashlib.sha256("\n".join(files).encode()).hexdigest(),
           "lake_manifest_sha256": sha(os.path.join(r, "lake-manifest.json")),
           "targets_rows": summary[p]["targets"],
           "targets_sha256": sha(os.path.join(outdir, p + ".jsonl")),
           "bundle_targets_sha256": sha(os.path.join(bundle, "manifests/targets", p + ".jsonl"))}
    want = {"repo_head": rec["repo_head"], "n_files": rec["n_files"], "roster_sha256": rec["roster_sha256"],
            "lake_manifest_sha256": rec["lake_manifest_sha256"], "targets_rows": tl["rows"],
            "targets_sha256": tl["sha256"], "bundle_targets_sha256": tl["sha256"]}
    res = {k: got[k] == want[k] for k in want}
    allok &= all(res.values())
    print(p, json.dumps(res), "position", summary[p]["position"])
print("ROSTER_ALL_MATCH" if allok else "ROSTER_MISMATCH")
