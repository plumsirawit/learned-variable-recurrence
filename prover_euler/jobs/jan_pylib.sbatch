#!/bin/bash
# One-off: install pyarrow into a private scratch library ($PE_ROOT/pylib) used by the January runner (PYTHONPATH).
#SBATCH -A ls_math
#SBATCH --job-name=pe-pylib
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=4g
#SBATCH --time=00:30:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
module load eth_proxy 2>/dev/null || true
"$HOME/.local/bin/uv" pip install --no-cache --python "$PE_PY" --target "$PE_ROOT/pylib" pyarrow 2>&1 | tail -3
PYTHONPATH="$PE_ROOT/pylib" "$PE_PY" -c "import pyarrow, numpy; print('PYARROW', pyarrow.__version__, 'numpy', numpy.__version__)"
