#!/bin/bash
# Dev panel (710 keys, read in place) header-shape probe on Mathlib 0c200c9b (env-train). Aggregates only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-dpprobe
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=40g
#SBATCH --time=00:30:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
python3 -I - "$DP_KEYS" "$PE_TRAIN_REPO" <<'PY'
import sys, re, collections, os
keys = [l.rstrip("\n").split("\t") for l in open(sys.argv[1])]
M = sys.argv[2]; C = collections.Counter(); kw = collections.Counter(); first = collections.Counter()
for f in sorted({k[0] for k in keys}):
    L = open(os.path.join(M, f)).read().splitlines()
    C["module_line"] += any(l.strip() == "module" for l in L[:40])
    C["public_import"] += any(l.startswith("public import") for l in L)
    C["meta_import"] += any(re.match(r"(public )?meta import", l) for l in L)
    C["plain_import"] += any(l.startswith("import ") for l in L)
    C["public_section"] += any(re.match(r"(@\[expose\] )?public section", l) for l in L)
    C["files"] += 1
for f, dl in keys:
    L = open(os.path.join(M, f)).read().splitlines(); ln = L[int(dl) - 1]
    m = re.search(r"\b(theorem|lemma|instance|def|abbrev|example)\b", ln)
    kw[m.group(1) if m else "none_on_line"] += 1
    first[re.sub(r"\s.*", "", ln.strip())[:12]] += 1
print("FILES", dict(C)); print("DECL_KW", dict(kw)); print("LINE_START", first.most_common(12))
PY
