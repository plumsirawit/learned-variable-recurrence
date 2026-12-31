"""Guarded random F2 rehearsal. No external parent accepted."""

import os
import time
from .guard import check, require_gpu_admission
from .f2_scan import F
from .rehearse import run

if __name__ == "__main__":
    check()
    require_gpu_admission()
    if os.environ.get("D2_GUARD") != "active":
        raise RuntimeError("use reservation guard")
    path = F / ("run-" + str(time.time_ns()))
    path.mkdir(mode=0o700)
    print(path, flush=True)
    run(path)
