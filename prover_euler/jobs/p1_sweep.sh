#!/bin/bash
# Probe 1 Part B sweep driver (login node: submission and sacct accounting only, no compute).
# 24 cells = {rln21m_s1_run2, rln21m_s2_run, rln42m_s1_run, rln42m_s2_run} x r in {1,6,12,2,4,8} (this order, so a
# truncated sweep still spans the range), RTX 2080 Ti, W=6, cached decoder, seed 41, miniF2F Valid.
# Ledger line "probe1": pe-p1* jobs since probe1_ledger_start.txt; caps 8 GPU-h / 40 consumed core-h; stop at 95%:
# no new submission once used + running-elapsed + a per-cell reserve would pass 95%; cancel running cells at 95%.
set -uo pipefail
source ~/.lvr-prover-euler.env; export PE_CODE=$HOME/lvr-prover-euler/prover_euler
START=$(cat "$PE_ROOT/work/probe1_ledger_start.txt"); GCAP=7.6; CCAP=38.0; MAXRUN=${MAXRUN:-8}
CK="rln21m_s1_run2 rln21m_s2_run rln42m_s1_run rln42m_s2_run"; CELLS=()
for r in 1 6 12 2 4 8; do for c in $CK; do CELLS+=("$c:$r"); done; done
ledger(){  # "gpu_h core_h" for pe-p1*: GPU-h = elapsed of allocations; core-h = TotalCPU of their steps (sacct -X with -u
           # reports TotalCPU 0, so steps are summed); running jobs add elapsed x cpus as a conservative bound.
  sacct -u "$USER" -n -P -S "$START" -o JobID,JobName,ElapsedRaw,TotalCPU,AllocTRES,State | awk -F'|' '
    function sec(t,  a,n,d,h){ d=0; if (index(t,"-")) { split(t,a,"-"); d=a[1]; t=a[2] } n=split(t,a,":");
      if (n==3) h=a[1]*3600+a[2]*60+a[3]; else if (n==2) h=a[1]*60+a[2]; else h=t; return d*86400+h }
    $1 !~ /\./ { mine[$1] = ($2 ~ /^pe-p1/); if (mine[$1]) { if ($5 ~ /gres\/gpu=1/) G += $3/3600;
        if ($6 ~ /RUNNING/) { match($5, /cpu=[0-9]+/); C += $3*substr($5, RSTART+4, RLENGTH-4)/3600; run[$1]=1 } } next }
    { split($1, p, "."); if (mine[p[1]] && !run[p[1]]) C += sec($4)/3600 }
    END { printf "%.3f %.3f\n", G, C }'; }
SUB="$PE_ROOT/work/p1_submitted.txt"; touch "$SUB"
i=0; declare -A JOB
while :; do
  read G C < <(ledger)
  NRUN=$(squeue -u "$USER" -h -n pe-p1cell | wc -l)
  if awk -v g="$G" -v c="$C" -v G="$GCAP" -v Cc="$CCAP" 'BEGIN{exit !(g>=G || c>=Cc)}'; then
    echo "$(date +%T) STOP_95 gpu_h=$G core_h=$C"; scancel -u "$USER" -n pe-p1cell; break; fi
  if [ $i -lt ${#CELLS[@]} ] && [ "$NRUN" -lt "$MAXRUN" ]; then
    # reserve per running cell: 0.35 GPU-h / 2.0 core-h (upper bound of one r = 12 42M cell from the first measurements)
    if awk -v g="$G" -v c="$C" -v n="$NRUN" -v G="$GCAP" -v Cc="$CCAP" 'BEGIN{exit !(g+0.35*(n+1)<G && c+2.0*(n+1)<Cc)}'; then
      if grep -qx "${CELLS[$i]}" "$SUB"; then i=$((i+1)); continue; fi
      IFS=: read ck r <<< "${CELLS[$i]}"
      j=$(sbatch --parsable --gpus=rtx_2080_ti:1 --cpus-per-task=6 --mem-per-cpu=5g --tmp=25g --time=04:00:00 --job-name=pe-p1cell \
        --export=ALL,CKPT=$ck,PANEL=miniF2F_Valid,SEED=41,TAG=p1_r${r}_$ck,W=6,DECODER=cached,R_TEST=$r \
        -o "$PE_ROOT/logs/p1_r${r}_${ck}_%j.log" "$PE_CODE/jobs/minif2f_cell.sbatch")
      echo "${CELLS[$i]}" >> "$SUB"; echo "$(date +%T) SUBMIT $ck r=$r job=$j ledger gpu_h=$G core_h=$C"; i=$((i+1)); sleep 5; continue
    elif [ "$NRUN" -eq 0 ]; then echo "$(date +%T) BUDGET_HOLD next=${CELLS[$i]} gpu_h=$G core_h=$C (not run)"; i=${#CELLS[@]}; fi
  fi
  [ $i -ge ${#CELLS[@]} ] && [ "$NRUN" -eq 0 ] && { echo "$(date +%T) SWEEP_DONE gpu_h=$G core_h=$C submitted=$i/${#CELLS[@]}"; break; }
  sleep 60
done
