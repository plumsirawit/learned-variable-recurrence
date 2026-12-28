#!/bin/bash
# Python venv (Python 3.12, torch matching Zahedi's 2.16.0+cu132, numpy; transformers for the pilot)
# built in $TMPDIR and stored as a single archive. Usage: sbatch --export=ALL,PE_ROOT build_pyenv.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-build-pyenv
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=40g
#SBATCH --time=02:00:00
set -euo pipefail; : "${PE_ROOT:?}"
module load eth_proxy; umask 077
W="$TMPDIR/pe-py"; mkdir -p "$W"; cd "$TMPDIR"
export UV_CACHE_DIR="$TMPDIR/uvcache" UV_PYTHON_INSTALL_DIR="$W/python" HOME="$TMPDIR"
curl -fsSL -o uv.tgz https://github.com/astral-sh/uv/releases/download/0.9.5/uv-x86_64-unknown-linux-gnu.tar.gz
tar -xzf uv.tgz; UV="$TMPDIR/uv-x86_64-unknown-linux-gnu/uv"
"$UV" python install 3.12
"$UV" venv --python 3.12 --relocatable "$W/venv"
TORCH_SPEC="torch==2.16.0"
"$UV" pip install --python "$W/venv/bin/python" --index-url https://download.pytorch.org/whl/cu132 --extra-index-url https://pypi.org/simple "$TORCH_SPEC" numpy \
  || { echo "WARN cu132 index failed; trying default index"; "$UV" pip install --python "$W/venv/bin/python" "$TORCH_SPEC" numpy; }
"$UV" pip install --python "$W/venv/bin/python" "transformers>=4.50,<5" safetensors accelerate
"$W/venv/bin/python" -c 'import torch,numpy,transformers,sys;print("python",sys.version.split()[0],"torch",torch.__version__,"cuda",torch.version.cuda,"numpy",numpy.__version__,"transformers",transformers.__version__)' | tee "$W/VERSIONS.txt"
"$UV" pip freeze --python "$W/venv/bin/python" > "$W/FREEZE.txt"
echo "files=$(find "$W" | wc -l)"; du -sh "$W"
NAME="pyenv-$(date +%Y%m%d)"
tar -C "$TMPDIR" -cf - pe-py | zstd -q -T8 -3 -o "$TMPDIR/$NAME.tar.zst"
cp "$TMPDIR/$NAME.tar.zst" "$PE_ROOT/toolchains/$NAME.tar.zst.part" && mv "$PE_ROOT/toolchains/$NAME.tar.zst.part" "$PE_ROOT/toolchains/$NAME.tar.zst"
cp "$W/VERSIONS.txt" "$PE_ROOT/toolchains/$NAME.VERSIONS.txt"; cp "$W/FREEZE.txt" "$PE_ROOT/toolchains/$NAME.FREEZE.txt"
(cd "$PE_ROOT/toolchains" && sha256sum "$NAME.tar.zst" | tee "$NAME.tar.zst.sha256")
