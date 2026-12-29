# Ribeiro pilots V and N: runbook for LVR Ribeiro

**Specs:** `reports/science_v2/programme_c/ribeiro_pilotN_search_tricks_spec.md` and `ribeiro_pilotV_value_spec.md`. **Code:** this folder at the commit named in each spec's Amendment 1.

Run nothing past stage A until Amendment 1 of the relevant spec is on `main`.

**Rules (director `188cee1c` + `ee5e3b17`):**
- ≤ 10 GPU-h and ≤ 60 core-h per pilot.
- dquell's nice-19 job gets the voluntary handoff: an empty CUDA context, wait ≤ 60 s, otherwise run alongside. No signals. Log every attempt in `reports/ribeiro/STATUS.md`.
- Per-item outputs are mode 600 under `/tmp/spongn`. Git gets aggregates only.

## 0. Variables (fill once; all under /tmp/spongn)

```bash
RB=/tmp/spongn/lvr                 # this repo, checked out at the Amendment-1 commit
PE=/tmp/spongn/pe                  # prover_euler/ at bc1824e9: git -C $RB show bc1824e9:prover_euler/pe_kvpolicy.py > $PE/pe_kvpolicy.py
BUNDLE=/tmp/spongn/driver_bundle/unpacked   # the verified Programme C driver bundle (code/evaldev, code/anc12)
REPO=/tmp/spongn/repo              # the directory that provides the track_d2 package to pe_kvpolicy (as pe_search --repo)
VALID_ENV=...; VALID_TC=...        # miniF2F Valid env (Lean 4.24.0, Mathlib f897ebcf) and its toolchain bin
TRAIN_ENV=...; TRAIN_TC=...        # training pin env (Lean v4.37.0-rc2, Mathlib 0c200c9, REPL 7cd717a) and toolchain bin
VALID_T=...                        # the 244 Valid targets file the bundle's build_targets produced (verified 20:49 UTC)
CK_D8=.../D8-42M_s1/pass4_step72502.pt; CK_RL=.../R-LN-21M_s1/pass4_step72502.pt
PY=...                             # python with torch (CUDA); run every rp_* script with $PY -I
O=/tmp/spongn/rp_out; mkdir -p $O; chmod 700 $O
S="$PY -I $RB/ribeiro_pilots/rp_search.py --bundle $BUNDLE --repo $REPO --pe-dir $PE"
```

## A. Before Amendment 1 (no pilot search)

1. **Unit tests:** `cd $RB/ribeiro_pilots && $PY rp_tests.py && $PY rp_mocktest.py $PE` must print `"ok": true` twice. The mock test runs the real `pe_kvpolicy.py` against mocks of the bundle interfaces.
2. **Report three facts from the bundle's `search.py`/`driver_py.py`** (aggregates or one-line descriptions only; no code is published):
   - **(a)** What `Driver.tactic` returns for a tactic that errors (status letter and payload type). Does `TheoremSearch` call `undo()` or `reset()` itself after an error, or after an open result before the next candidate? This binds `rp_trace.ERR` and validates the CYC discard path.
   - **(b)** The join probe, on 4 Valid targets (base arm, no other change):
     ```bash
     $S --ckpt $CK_D8 --targets $VALID_T --env-repo $VALID_ENV --toolchain-bin $VALID_TC --workdir $O/w_probe \
        --out $O/probe.jsonl --seed 41 --arm base --limit 4 --join-probe
     ```
     Report the printed `join_probe` counts. They bind `rp_value.JOIN`.
   - **(c)** A **proposed diff** for `rp_hooks.install_value_priority`: the one line or method of `TheoremSearch` that computes a child's priority, wrapped as described in that file. Push it to a branch. Science reviews it and writes Amendment 1.

## B. Gate (shared by both pilots; charged to N)

`hwcmp50` (the 50-target roster), both parents, Valid, seed 41, budget 8, base arm:

```bash
for P in D8 RL; do CK=$([ $P = D8 ] && echo $CK_D8 || echo $CK_RL)
  for i in 0 1 2 3; do $S --ckpt $CK --targets $VALID_T --select HWCMP50_ROSTER.txt --env-repo $VALID_ENV \
     --toolchain-bin $VALID_TC --workdir $O/w_gate_${P}_$i --out $O/gate_$P.$i.jsonl --seed 41 --arm base \
     --shard $i/4 --label $P > $O/gate_$P.$i.log 2>&1 & done; done; wait
$PY -I $RB/ribeiro_pilots/rp_compare.py --ref ZAHEDI_HWCMP50_REF.jsonl --run $(ls $O/gate_*.jsonl | paste -sd,)
```

- **Pass** (`gate_pass: true`): BASE = the Programme C Valid seed-41 cells (staged by the director).
- **Fail:** run BASE on ribeiro: stage C's loop with `--arm base` on all 244 targets.
- **Post** the compare JSON and a projection (from the gate's measured wall time and CPU) in STATUS before stage C.

## C. Pilot N

**Smoke first:** 8 targets × arms {base, cyc, div, both} × both parents (`--limit 8`). Check:
- `base` reproduces the gate or reference items exactly;
- `cyc` reports `cyc_discards` and never raises;
- `div` reports `distinct_first ≥ 4` per call on average.

**Then the full arms, one (arm, parent) at a time or two concurrently, 8 shards each:**

```bash
for ARM in cyc div both; do for P in D8 RL; do CK=$([ $P = D8 ] && echo $CK_D8 || echo $CK_RL)
  for i in $(seq 0 7); do $S --ckpt $CK --targets $VALID_T --env-repo $VALID_ENV --toolchain-bin $VALID_TC \
     --workdir $O/w_${ARM}_${P}_$i --out $O/N_${ARM}_$P.$i.jsonl --seed 41 --arm $ARM --cap 2 --shard $i/8 \
     --label $P --resume > $O/N_${ARM}_$P.$i.log 2>&1 & done; wait; done; done
```

- **Cap check:** after the first ~100 searches, post the projected total. Stop if it is over 10 GPU-h or 60 core-h. Drop `both` first.
- **Analysis** (aggregates to STATUS; Science writes the report):
  ```bash
  $PY -I $RB/ribeiro_pilots/rp_mcnemar.py BASE.jsonl CYC=$(ls $O/N_cyc_*.jsonl|paste -sd,) \
      DIV=$(ls $O/N_div_*.jsonl|paste -sd,) BOTH=$(ls $O/N_both_*.jsonl|paste -sd,)
  ```
- **Also post:** per arm, the sums of `rp.cyc_discards`, `rp.cyc_root` and `rp.open_results`, and the means of `rp.distinct_first_char` and `rp.distinct_cands` per call. Add wall time, clock stops and tactic timeouts.

## D. Pilot V

1. **Targets at the training pin** (Prover-Euler's builder, unchanged):
   ```bash
   $PY -I $PE/pe_c1_targets.py $TRAIN_MATHLIB $RB/reports/science_v2/programme_c/c1_target_pool.jsonl $O/c1pool_targets.jsonl
   ```
   Get `pe_c1_targets.py` with `git show bc1824e9:prover_euler/pe_c1_targets.py`, and report its aggregate counts.
2. **Trace searches,** seed 301, the 412 trace targets, both parents, `--trace-all`, 8 shards each:
   ```bash
   $S --ckpt $CK --targets $O/c1pool_targets.jsonl --select-split $RB/reports/science_v2/programme_c/ribeiro_pilotV_split.json:trace \
      --env-repo $TRAIN_ENV --toolchain-bin $TRAIN_TC --workdir $O/w_tr_${P}_$i --out $O/V_trace_$P.$i.jsonl \
      --seed 301 --arm base --trace-all --shard $i/8 --label $P --resume
   ```
   **Cap check** after the first 100 searches (spec V §8).
3. **Head per parent:**
   ```bash
   $PY -I $RB/ribeiro_pilots/rp_train_head.py --bundle $BUNDLE --repo $REPO --pe-dir $PE --ckpt $CK --join "<JOIN>" \
       --out-dir $O/head_$P "$O/V_trace_$P.*.jsonl"
   ```
   Post `metrics.json`. If `gate_V0_auc_gt_0_6` or `enough_positives` is false for a parent, that parent stops here.
4. **λ-slice,** seed 302, the 100 slice targets, λ ∈ {0, 0.5, 1, 2}, `--arm value --head $O/head_$P/head.pt --lam L --select-split …:lambda_slice`, training-pin env.
   - λ* = the most verified solves; ties go to the smaller λ.
   - If λ* = 0, that parent's Valid cell is not run.
5. **Valid V cells** at λ*, seed 41: `--arm value --lam λ*` on `$VALID_T`. Then `rp_mcnemar.py BASE.jsonl V=…`.

## E. Records

**STATUS gets, per stage:**
- wall time, GPU-h (wall while our processes hold the card) and core-h (`/usr/bin/time` or cgroup accounting);
- dquell handoff attempts;
- the aggregates above.

**Nothing item-level goes to git.**
