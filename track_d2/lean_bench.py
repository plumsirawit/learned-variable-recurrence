"""Cold-process scheduler calibration. Only locally generated, trusted sources."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time


def check(item):
    i, core = item
    if Path('/tmp/spongn/d2/STOP').exists():
        raise RuntimeError('D2 stop')
    valid = i % 4 != 0
    src = f"""import Lean
theorem check_{i} (x y : Nat) (h : x + {i} ≤ y) : x ≤ y + {i} := by
  {'omega' if valid else 'rfl'}
#print axioms check_{i}
"""
    start = time.monotonic()
    result = subprocess.run(['taskset', '-c', str(core), sys.argv[1], '-j1', '--stdin'],
                            input=src, capture_output=True, text=True, timeout=30)
    msg = result.stdout + result.stderr
    if valid:
        if result.returncode or 'sorry' in msg or 'warning:' in msg or 'axioms' not in msg:
            raise RuntimeError(msg[:500])
    elif result.returncode != 1 or 'error:' not in msg or 'rfl' not in msg:
        raise RuntimeError(msg[:500])
    return time.monotonic()-start


if __name__ == '__main__':
    if '4.37.0-rc2' not in subprocess.check_output([sys.argv[1], '--version'], text=True):
        raise ValueError('wrong compiler')
    for workers in (1, 4, 16, 32):
        start = time.monotonic()
        if not set(range(workers)) <= os.sched_getaffinity(0):
            raise RuntimeError('affinity')
        with ThreadPoolExecutor(max_workers=workers) as pool:
            times = list(pool.map(check, [(i, i % workers) for i in range(64)]))
        seconds = time.monotonic()-start
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        print(json.dumps(dict(workers=workers, checks=64, valid=48, expected_errors=16,
                              seconds=seconds, per_s=64/seconds, p95=sorted(times)[60],
                              max_rss_kib=usage.ru_maxrss, cpu_cumulative=usage.ru_utime+usage.ru_stime)),
              flush=True)
