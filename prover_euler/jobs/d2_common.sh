# Instrumented REPL builder for C1 diagnosis D2 (LVR-FormalMath REPRODUCE.md recipe). Source after pe_common.sh.
# d2_irepl PROFILE REPL_CHECKOUT OUTDIR  -> builds OUTDIR/.lake/build/bin/repl (source hashes checked by prepare_repl)
d2_prep(){ local D="$PE_ROOT/datasets/LVR-FormalMath-v0.4@462fc86c91cb"; mkdir -p "$TMPDIR/prep"
  cp "$D/settings.json" "$TMPDIR/prep/"
  "$PE_PY" -I -c 'import sys,re; t=open(sys.argv[1]).read(); m=re.search(r"```python\n(.*?)```", t, re.S); open(sys.argv[2],"w").write(m.group(1))' \
    "$D/REPRODUCE.md" "$TMPDIR/prep/prepare_repl.py"; export D2_PREP="$TMPDIR/prep"; }
d2_irepl(){ local P=$1 CHK=$2 OUT=$3
  (cd "$D2_PREP" && "$PE_PY" prepare_repl.py "$P" "$CHK" "$OUT") || return 1
  cp "$CHK"/lakefile.* "$CHK"/lean-toolchain "$OUT"/ ; [ -f "$CHK/lake-manifest.json" ] && cp "$CHK/lake-manifest.json" "$OUT"/
  (cd "$OUT" && lake build 2>&1 | tail -2) && test -x "$OUT/.lake/build/bin/repl"; }
