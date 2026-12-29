#!/bin/bash
# Private package for Ribeiro's fixed-dose re-fit (director eff80233): C1b union pairs, replay materials, train-file
# exclusion list, fine-tune config and code references, SHA256SUMS. One tar in the durable project area.
#SBATCH -A ls_math
#SBATCH --job-name=pe-pkg
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=01:00:00
set -euo pipefail; umask 077
W="$TMPDIR/c1b_union_pairs_for_ribeiro"; mkdir -p "$W"/{pairs,replay,exclusion,config,code}
C="$PE_ROOT/work/c1b"; R="$PE_ROOT/work/repo"; B="$PE_ROOT/driver_bundle/unpacked"
for P in d842m_s1_run d842m_s2_run rln21m_s1_run2 rln21m_s2_run; do
  cp "$C/pairs_r2_$P.jsonl" "$W/pairs/union_r1r2_$P.jsonl"; cp "$C/pairs_r1_$P.jsonl" "$W/pairs/round1_$P.jsonl"
  cp "$C/pairs_r1_$P.stats.json" "$C/pairs_r2_$P.stats.json" "$W/pairs/" 2>/dev/null || true
  for K in student control; do for f in "$C/ckpt/r1_${K}_$P.pt.run_log.jsonl" "$C/ckpt/r1_${K}_$P.pt.select.json"; do [ -f "$f" ] && cp "$f" "$W/config/"; done; done
  sha256sum "$PE_ROOT/programme_c_fits/$P/pass4_step72502.pt" | sed "s|  .*|  parent_$P/pass4_step72502.pt|" >> "$W/config/parent_checkpoints.sha256"
done
cp -r "$PE_ROOT/work/anc12/prep_full" "$W/replay/prep_full"
cp "$PE_ROOT/work/anc12/rows.jsonl" "$W/replay/rows.jsonl"
cp "$PE_ROOT/work/d2/pairs_index.jsonl.gz" "$W/replay/rows_index.jsonl.gz"
cp "$R/track_d2/programme_c/sampler.py" "$R/track_d2/programme_c/model.py" "$W/code/"
cp "$B/code/anc12/prep.py" "$B/code/anc12/scan.py" "$W/code/" 2>/dev/null || true
cp "$PE_CODE/pe_c1b_finetune.py" "$PE_CODE/pe_c1b_pairs.py" "$PE_CODE/jobs/c1b_ft.sbatch" "$W/code/"
python3 -I - "$PE_ROOT" "$W" <<'PY'
import gzip, json, sys, os
root, w = sys.argv[1:3]
rep = set(); sp = {}
for l in gzip.open(f"{root}/work/d2/pairs_index.jsonl.gz", "rt"):
    r = json.loads(l); rep.add(r["f"]); sp[r["s"]] = sp.get(r["s"], 0) + 1
tg = {json.loads(l)["rel"] for l in open(f"{root}/work/c1/c1_targets_proposal.jsonl")}
for name, s in (("replay_train_files.txt", rep), ("c1b_pool_target_files_all512.txt", tg), ("exclude_union.txt", rep | tg)):
    open(f"{w}/exclusion/{name}", "w").write("\n".join(sorted(s)) + "\n")
json.dump({"replay_rows_by_split": sp, "replay_files": len(rep), "pool_files": len(tg), "union_files": len(rep | tg),
           "pool_files_not_in_replay": len(tg - rep)}, open(f"{w}/exclusion/counts.json", "w"), indent=1)
print(open(f"{w}/exclusion/counts.json").read())
PY
cat > "$W/README.md" <<'MD'
# C1b union pairs for Ribeiro's fixed-dose re-fit (private; Prover-Euler, 30 Dec 2026)

pairs/union_r1r2_<parent>.jsonl : exactly the self pairs fed to the C1b round-2 student fine-tunes ({"g": [goal, ...], "t": tactic};
  rounds 1+2 union, deduplicated; prereg 13228254 §3.4). round1_<parent>.jsonl: the round-1 set. *.stats.json: aggregates.
replay/ : the C1 / C1b replay stream. prep_full/ is the bundle prep.py encoding of the 1,160,027 LVR-FormalMath v0.3.2 pair
  occurrences (rows.jsonl, from dataset LVR-FormalMath-v0.4@462fc86c91cb pairs view via the bundle scan.py + prep.py).
  rows_index.jsonl.gz: per row (file f, ordinal o, identity id, split s), aligned with rows.jsonl.
  C1b round r replay order: S = sampler.order(n_rows, 20261231 + r, 0) (code/sampler.py). Student batch t = 48 self rows +
  S[64t:64t+16]; control batch t = S[64t:64t+64]. Self rows: per epoch random.Random(7919*(10*seed+r) + epoch).shuffle.
exclusion/ : replay_train_files.txt (every file with a replay row), c1b_pool_target_files_all512.txt (files of all 512 pool
  ranks), exclude_union.txt (both). A disjoint held-out set must avoid exclude_union.txt.
config/ : C1b round-1 student/control run logs and selections; parent checkpoint sha256. Fine-tune: restart from the pass-4
  parent (weights + AdamW state), batch 64, U_max = max(50, ceil(4 N/48)), 20-update warmup, cosine to 0, lr in {3e-6, 1e-5},
  C1b-val NLL every ceil(U_max/8); bf16 autocast, clip 1.0, AdamW(.9,.95, wd .01). code/: pe_c1b_finetune.py etc.
Code: prover-euler branch commit in CODE_COMMIT.txt; model code = Zahedi branch b64fbd7a; driver bundle unchanged.
MD
{ echo "prover-euler $(git -C "$PE_CODE/.." rev-parse HEAD 2>/dev/null || echo unknown)"; echo "zahedi_branch_model_code $(cat "$R/ZAHEDI_BRANCH_COMMIT")"; } > "$W/CODE_COMMIT.txt"
(cd "$W" && find . -type f ! -name SHA256SUMS | sort | xargs sha256sum > SHA256SUMS)
OUT="$PE_DURABLE/c1b_union_pairs_for_ribeiro.tar"
tar -C "$TMPDIR" -cf "$OUT.part" c1b_union_pairs_for_ribeiro && mv "$OUT.part" "$OUT"
(cd "$PE_DURABLE" && sha256sum c1b_union_pairs_for_ribeiro.tar > c1b_union_pairs_for_ribeiro.tar.sha256 && cat c1b_union_pairs_for_ribeiro.tar.sha256)
ls -la "$OUT"; tar -tf "$OUT" | wc -l
