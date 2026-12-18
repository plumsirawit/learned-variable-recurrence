#!/bin/bash
#SBATCH --job-name=lvr-c01r
#SBATCH --time=00:45:00
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=5G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
out=track_c/runs/$SLURM_JOB_ID
export MODE=full SHARDS="${SLURM_CPUS_PER_TASK:?}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LEAN_NUM_THREADS=1
test ! -f STOP && test ! -f PAUSE || exit 2
lean="$HOME/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean"
date -Is
git rev-parse HEAD
sha256sum track_c/{Collect.lean,parallel.sh}
"$lean" --version
pids=()
for ((i=0;i<SHARDS;i++)); do
  SHARD=$i "$lean" -j1 track_c/Collect.lean > "$out.$i.part" 2>&1 &
  pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
test "$failed" -eq 0
python3 - "$out" "${1:-}" <<'PY'
import sys,os
from pathlib import Path
from track_c.analyze import load
out, old = sys.argv[1:]
with open(out+'.partial','w') as dest:
    total = 0
    for i in range(int(os.environ['SHARDS'])):
        path = f'{out}.{i}.part'
        data,_=load(path)
        print(i,len(data))
        total+=len(data)
        with open(path) as src:
            dest.writelines(l for l in src if l.startswith('ROW '))
    print('DONE', total, file=dest)
data,_=load(out+'.partial')
assert total==44852
def keys(rows):
    return {(r['module'],r['name'],r['type']) for r in rows}
if old:
    assert keys(load(old)[0])==keys(data)
print('grind',sum(r['r'][4][0]=='ok' for r in data),'omega',sum(r['r'][3][0]=='ok' for r in data))
Path(out+'.partial').replace(out+'.raw')
PY
date -Is
