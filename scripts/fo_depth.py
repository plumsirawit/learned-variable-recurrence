#!/usr/bin/env python3
"""pd_depth.py with LVR_DS / LVR_RUNS path overrides (followons; hosts other than swart). Same arguments as pd_depth.py:
  fo_depth.py RUN_DIR OUT_JSON [--device cuda]"""
import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv; sys.argv = [sys.argv[0]]
import train_tacgen as TG  # noqa: E402
sys.argv = _argv
if os.environ.get("LVR_DS"):
    TG.DS = Path(os.environ["LVR_DS"])
runpy.run_path(str(Path(__file__).resolve().parent / "pd_depth.py"), run_name="__main__")
