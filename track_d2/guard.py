"""Single-host GPU reservation guard. Run only from the private D2 workspace."""
import ctypes
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

ROOT = Path('/tmp/spongn/d2')
CUTOFF = dt.datetime.fromisoformat('2027-01-01T00:00:00+01:00').timestamp()
START = dt.datetime.fromisoformat('2026-12-21T00:00:00+01:00').timestamp()


def check():
    if socket.gethostname().split('.')[0] != 'zahedi' or not START <= time.time() < CUTOFF-300:
        raise RuntimeError('outside D2 window or host')
    if (ROOT / 'STOP').exists() or Path('STOP').exists():
        raise RuntimeError('stopped')


def gpu_pids():
    data = subprocess.check_output(['nvidia-smi', '--query-compute-apps=pid',
                                    '--format=csv,noheader,nounits'], text=True, timeout=5)
    return {int(x) for x in data.splitlines()} - {os.getpid()}


def readiness():
    pids = gpu_pids()
    for pid in pids:
        if subprocess.check_output(['ps', '-p', str(pid), '-o', 'user=,ni='],
                                   text=True).split() != ['dquell', '19']:
            raise RuntimeError('unexpected GPU occupant')
    cuda = ctypes.CDLL('libcuda.so.1')
    if cuda.cuInit(0):
        raise RuntimeError('CUDA unavailable')
    n = ctypes.c_int()
    if cuda.cuDeviceGetCount(ctypes.byref(n)) or n.value != 3:
        raise RuntimeError('expected three GPUs')
    until = time.monotonic()+53
    for device in range(3):
        ctx = ctypes.c_void_p()
        if cuda.cuDevicePrimaryCtxRetain(ctypes.byref(ctx), device):
            raise RuntimeError('context unavailable')
    while time.monotonic() < until:
        check()
        others = gpu_pids()
        if not others:
            print('all three released', flush=True)
            return
        if others - pids:
            break
        time.sleep(1)
    raise RuntimeError('GPU still in use, releasing contexts')


def require_gpu_admission():
    raise RuntimeError('Single demonstrator complete. No admitted GPU run.')


def main():
    require_gpu_admission()
    continuation = sys.argv[1:] == ['demo29-reviewed']
    if not continuation and sys.argv[1:] != ['demo29']:
        require_gpu_admission()
    if CUTOFF-time.time() < 3000:
        raise RuntimeError('insufficient reservation')
    if (ROOT / 'demo29').exists() != continuation or (ROOT/'demo29'/'reviewed.json').exists():
        raise RuntimeError('one run only')
    check()
    os.umask(0o077)
    lock = (ROOT / 'gpu.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    journal = ROOT / 'gpu.jsonl'
    used = 0
    if journal.exists():
        for line in journal.read_text().splitlines():
            used += json.loads(line)['charge']
    seconds = min(2375, int((7200-used)/3)-15, int(CUTOFF-time.time())-320)
    if seconds < 120:
        raise RuntimeError('GPU budget')
    if seconds < 900:
        raise RuntimeError('insufficient remaining budget')
    if continuation:
        seconds = min(seconds, 300)
    start = time.monotonic()
    def log(**row):
        with journal.open('a') as f:
            print(json.dumps(dict(utc=time.time(), **row)), file=f)
            f.flush()
            os.fsync(f.fileno())
    reserved = (seconds+15)*3
    log(charge=reserved, event='reserve')
    process = None
    status = 'aborted'
    try:
        readiness()
        import shutil
        if shutil.disk_usage(ROOT).free < 140 * (1 << 30):
            raise RuntimeError('scratch headroom')
        env = dict(os.environ, D2_GUARD='demo29', CUDA_VISIBLE_DEVICES='0,1,2', OMP_NUM_THREADS='2',
                   OPENBLAS_NUM_THREADS='1', CUBLAS_WORKSPACE_CONFIG=':4096:8',
                   CUDA_CACHE_PATH=str(ROOT/'cuda'), TORCH_HOME=str(ROOT/'torch'))
        args = ['reviewed'] if continuation else []
        process = subprocess.Popen([sys.executable, '-m', 'track_d2.demo', *args],
                                   env=env, start_new_session=True)
        while process.poll() is None:
            check()
            if time.monotonic()-start >= seconds:
                raise TimeoutError('wall limit')
            for pid in gpu_pids():
                try:
                    if os.getsid(pid) != process.pid:
                        raise RuntimeError('new workload')
                except ProcessLookupError:
                    continue
            time.sleep(1)
        if process.returncode:
            raise RuntimeError(f'suite exit {process.returncode}')
        status = 'complete'
    finally:
        if process is not None and process.poll() is None:
            import signal
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
        spent = (time.monotonic()-start)*3
        log(charge=spent-reserved, event=status, gpu_seconds=spent)


if __name__ == '__main__':
    main()
