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
  case "$dev" in *4090*) ;; *) if [ "${PE_HWGATE:-0}" = 1 ]; then pe_hwparity "$dev" || { echo "HWPARITY_FAIL $dev"; exit 1; }; fi ;; esac
  # C1b fine-tune twins (4090 / PRO 6000, addendum 7959be43): one race per (round, kind, parent), derived here so
  # already-queued jobs take part too.
  if [ -z "${RACE:-}" ] && [ "${SLURM_JOB_NAME:-}" = pe-c1bft ] && [ "${OUTTAG:-ckpt}" = ckpt ]; then
    RACE="c1bft_r${ROUND}_${KIND}_${CKPT}"
  fi
  if [ -n "${RACE:-}" ]; then
    mkdir -p "$PE_ROOT/work/locks"
    mkdir "$PE_ROOT/work/locks/$RACE" 2>/dev/null || { echo "RACE_LOST $RACE"; exit 0; }
    echo "${SLURM_JOB_ID:-} $dev" > "$PE_ROOT/work/locks/$RACE/owner"
    PE_RACE_LOCK="$PE_ROOT/work/locks/$RACE"
    # Addendum 2: the winner cancels its still-pending twins (same --comment = race name), so dependents waiting
    # with afterany on all twins start as soon as this job ends.
    for _j in $(squeue -u "$USER" -h -t PD -o '%i %k' | awk -v r="$RACE" -v me="${SLURM_JOB_ID:-}" '$2==r && $1!=me {print $1}'); do
      scancel "$_j" && echo "SIBLING_CANCELLED $_j"; done
    trap 'rc=$?; if [ $rc -ne 0 ]; then rm -rf "$PE_RACE_LOCK"; echo "RACE_RELEASED rc=$rc"; fi' EXIT   # a failed winner frees the twin
  fi
}

# ---- C1b claim-once pieces (Amendment 1d, director note 2026-12-29_c1b_rtx2080ti_offload.md).
# A piece = (round, parent, slot range); 12 pieces per parent, 4 inside each 4090 shard. The first job to start claims
# a piece by an atomic mkdir in the private workspace; a later job skips it. A piece is never searched twice.
C1B_PIECES="0:38 38:76 76:114 114:151 151:189 189:227 227:265 265:302 302:340 340:378 378:416 416:452"
pe_claim(){ # round parent lo:hi -> 0 if this job now owns the piece
  local d="$PE_ROOT/work/c1b/claims/r$1_$2_${3/:/-}"; mkdir -p "$PE_ROOT/work/c1b/claims"
  mkdir "$d" 2>/dev/null || return 1
  echo "${SLURM_JOB_ID:-} $(hostname) $(date -Is)" > "$d/owner"
}
# Queued 4090 round-1 pool jobs (TAG c1b_r1_<parent>_L4K_<lo>-<hi>) claim the pieces of their shard at start and
# search only those (PE_ALLOWED_SLOTS, read by pe_search.py); with nothing left to claim they exit at once.
if [[ "${TAG:-}" =~ ^c1b_r([12])_(.+)_L4K_([0-9]+)-([0-9]+)$ ]]; then
  _r=${BASH_REMATCH[1]}; _p=${BASH_REMATCH[2]}; _lo=${BASH_REMATCH[3]}; _hi=${BASH_REMATCH[4]}; _got=()
  for _pc in $C1B_PIECES; do a=${_pc%:*}; b=${_pc#*:}
    if [ "$a" -ge "$_lo" ] && [ "$b" -le "$_hi" ] && pe_claim "$_r" "$_p" "$_pc"; then _got+=("$_pc"); fi
  done
  if [ ${#_got[@]} -eq 0 ]; then echo "CLAIM_NONE $TAG: every piece already claimed; exiting without search"; exit 0; fi
  export PE_ALLOWED_SLOTS=$(IFS=,; echo "${_got[*]}"); echo "CLAIMED $TAG pieces=$PE_ALLOWED_SLOTS"
fi
