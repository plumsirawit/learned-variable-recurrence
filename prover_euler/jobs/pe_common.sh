# Common job setup: extract envs into $TMPDIR, fix the relocated venv, export paths.
set -euo pipefail; umask 077
pe_extract(){ mkdir -p "$TMPDIR/$2" && tar --zstd -xf "$1" -C "$TMPDIR/$2"; }
pe_py(){  # extract the python env and repoint the venv at its bundled interpreter
  pe_extract "$PE_ROOT/toolchains/pyenv-20261229.tar.zst" py
  local base; base=$(ls -d "$TMPDIR"/py/pe-py/python/cpython-3.12*/bin | head -1)
  ln -sf "$base/python3.12" "$TMPDIR/py/pe-py/venv/bin/python"
  sed -i "s|^home = .*|home = $base|" "$TMPDIR/py/pe-py/venv/pyvenv.cfg"
  export PE_PY="$TMPDIR/py/pe-py/venv/bin/python"
  "$PE_PY" -c 'import torch;print("torch",torch.__version__,"cuda_ok",torch.cuda.is_available(),torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")'
}
pe_mini(){ pe_extract "$PE_ROOT/toolchains/env-minif2f-20261228.tar.zst" mini
  export PE_MINI_REPO="$TMPDIR/mini/pe-env/miniF2F-lean4" PE_MINI_TC="$TMPDIR/mini/pe-env/toolchain/bin"; }
pe_post(){ pe_extract "$(ls "$PE_ROOT"/toolchains/env-post-*.tar.zst | tail -1)" post
  export PE_POST_REPO="$TMPDIR/post/pe-env/mathlib4" PE_POST_TC="$TMPDIR/post/pe-env/toolchain/bin"; }
pe_train(){ pe_extract "$PE_ROOT/toolchains/env-train-20261228.tar.zst" train
  export PE_TRAIN_REPO="$TMPDIR/train/pe-env/mathlib4" PE_TRAIN_TC="$TMPDIR/train/pe-env/toolchain/bin"; }
# ---- device gate (director, 29 Dec): duplicates of one logical job may be queued on several GPU types.
# A non-RTX-4090 device class must first pass the 50-target hardware parity (D8-42M s1, miniF2F Valid seed 41,
# the hwcmp50 sample: solved / expansion / verified identical to Zahedi's 50 outcomes); it runs once per class.
# Then RACE=<name>: the first copy to get here takes the lock; later copies exit at once (and are cancelled).
pe_hwparity(){
  local dev="$1" cls f; cls=$(echo "$dev" | tr -c 'A-Za-z0-9\n' '_'); f="$PE_ROOT/work/hwparity/$cls.json"
  mkdir -p "$PE_ROOT/work/hwparity"
  if [ ! -f "$f" ]; then
    if mkdir "$PE_ROOT/work/hwparity/$cls.lock" 2>/dev/null; then
      echo "HWPARITY_RUN $dev"; pe_mini
      local out="$PE_ROOT/work/results/hwcmp50_$cls"; mkdir -p "$out"
      for i in 0 1 2 3 4 5 6 7; do
        "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
          --ckpt "$PE_ROOT/programme_c_fits/d842m_s1_run/pass4_step72502.pt" --targets "$PE_ROOT/work/targets/miniF2F_Valid.jsonl" \
          --env-repo "$PE_MINI_REPO" --toolchain-bin "$PE_MINI_TC" --workdir "$TMPDIR/hwp/w$i" \
          --out "$out/shard$i.jsonl" --seed 41 --shard "$i/8" --label d842m_s1_run --select "$PE_ROOT/work/hwcmp50.txt" \
          > "$out/shard$i.log" 2>&1 &
      done; wait
      "$PE_PY" -I -c 'import json,sys,glob
z={r["rel"]:r for r in json.load(open(sys.argv[1]))["per_item"]}
e={}
for p in glob.glob(sys.argv[2]+"/shard*.jsonl"):
    for r in map(json.loads,open(p)): e[r["rel"]]=r
m=sum(k in e and e[k].get("solved_at")==z[k]["solved_at"] and bool(e[k].get("verified"))==bool(z[k]["verified"]) for k in z)
json.dump({"device":sys.argv[4],"of":len(z),"done":len(e),"match":m},open(sys.argv[3],"w")); print("HWPARITY",m,"/",len(z))' \
        "$PE_ROOT/hwcmp/hwcmp50_zahedi_outcomes.json" "$out" "$f" "$dev"
    else
      local n=0; while [ ! -f "$f" ] && [ $n -lt 120 ]; do sleep 30; n=$((n+1)); done
    fi
  fi
  [ -f "$f" ] && python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d["match"]==d["of"]==50 else 1)' "$f"
}
pe_gate(){
  local dev; dev=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1); echo "DEVICE $dev job=${SLURM_JOB_ID:-}"
  case "$dev" in *4090*) ;; *) pe_hwparity "$dev" || { echo "HWPARITY_FAIL $dev"; exit 1; } ;; esac
  if [ -n "${RACE:-}" ]; then
    mkdir -p "$PE_ROOT/work/locks"
    mkdir "$PE_ROOT/work/locks/$RACE" 2>/dev/null || { echo "RACE_LOST $RACE"; exit 0; }
    echo "${SLURM_JOB_ID:-} $dev" > "$PE_ROOT/work/locks/$RACE/owner"
  fi
}
