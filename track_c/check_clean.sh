#!/bin/bash
#SBATCH --job-name=lvr-c-clean
#SBATCH --time=00:08:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=1G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
[[ "$1" == c19 || "$1" == c21 ]]
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
python3 - "$base/$1-$2" <<'PY'
from pathlib import Path
import hashlib,json,sys
from collections import Counter
p = Path(sys.argv[1])
failures = Counter()
for rel,n,src in json.loads((p/"manifest.json").read_text())[4:]:
    h = hashlib.sha256(rel.encode()).hexdigest()
    row = json.loads((p/(h+".json")).read_text())
    for key,(code,t) in row["clean"].items():
        if not code:
            continue
        lines = (p/(h+"."+key+".log")).read_text(errors="replace").splitlines()
        errors = [s[:250] for s in lines if "error" in s.lower()]
        failures[(key.split("-")[-1],code)] += 1
        print(rel,key,code,t,errors[:3] if errors else [s[:180] for s in lines[-3:]])
print(failures)
PY
