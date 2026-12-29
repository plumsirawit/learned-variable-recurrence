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
