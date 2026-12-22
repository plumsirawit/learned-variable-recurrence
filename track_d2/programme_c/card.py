"""One L40S, one private lock and one fixed calibration suite. No resume or arbitrary command."""
import ctypes
import fcntl
import json
import os
import re
import signal
import time

from ..cpu_budget import require
from ..guard import ROOT
from ..teacher_pilot import occupants, read
from .limits import WORK, check, room

MAXIMUM = 6 * 3600
BOUND = 180


def journal_used(folder):
    used = 0
    for path in folder.glob("card-*.start"):
        limit = json.loads(path.read_bytes())["bound"]
        done = path.with_suffix(".end")
        charge = json.loads(done.read_bytes())["seconds"] if done.exists() else limit
        require(0 <= charge <= limit <= BOUND)
        used += charge
    return used


def write(path, row):
    with path.open("x") as f:
        json.dump(row, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def eligible(gpu):
    pids = occupants(gpu)
    return all(read("ps", "-p", str(pid), "-o", "user=,ni=").split() == ["dquell", "19"]
               for pid in pids)


def acquire(gpu):
    initial = occupants(gpu)
    require(eligible(gpu))
    signal.alarm(56)
    start = time.monotonic()
    cuda = ctypes.CDLL("libcuda.so.1")
    n, ctx = ctypes.c_int(), ctypes.c_void_p()
    require(not cuda.cuInit(0) and not cuda.cuDeviceGetCount(ctypes.byref(n)) and n.value == 1)
    require(not cuda.cuDevicePrimaryCtxRetain(ctypes.byref(ctx), 0))
    while time.monotonic() - start < 50:
        check()
        busy = occupants(gpu)
        if not busy:
            return
        if busy - initial:
            break
        time.sleep(1)
    cuda.cuDevicePrimaryCtxRelease_v2(0)
    raise RuntimeError("no voluntary yield")


def run():
    room(4 * 2**30)
    check(BOUND + 5)
    lock = (ROOT / "gpu.lock").open("ab")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    names = read("nvidia-smi", "--query-gpu=uuid,name", "--format=csv,noheader").splitlines()
    cards = [s.split(",")[0] for s in names if s.endswith(", NVIDIA L40S")]
    require(len(cards) == 3 and all(re.fullmatch("GPU-[a-f0-9-]{36}", g) for g in cards))
    options = [g for g in cards if eligible(g)]
    require(options and journal_used(WORK) + BOUND <= MAXIMUM)
    gpu = min(options, key=lambda g: len(occupants(g)))
    os.environ.update(CUDA_VISIBLE_DEVICES=gpu, CUDA_CACHE_PATH=str(WORK / "cache"),
                      TORCH_HOME=str(WORK), CUBLAS_WORKSPACE_CONFIG=":4096:8")
    receipt = WORK / ("card-" + os.urandom(8).hex() + ".start")
    write(receipt, dict(utc=time.time(), bound=BOUND, gpu=gpu))
    begin = time.monotonic()
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    status = "failed"
    try:
        acquire(gpu)
        signal.alarm(BOUND - 2 - int(time.monotonic()-begin))

        def ready():
            check()
            require(not occupants(gpu))

        ready()
        from .recovery import profile
        result = profile(ready)
        ready()
        write(receipt.with_suffix(".profile"), result)
        status = "ok"
        print(json.dumps(result), flush=True)
    finally:
        charge = min(BOUND, int(time.monotonic()-begin)+2)
        write(receipt.with_suffix(".end"), dict(utc=time.time(), status=status, seconds=charge))
        print("gpu_seconds", charge, "aggregate", journal_used(WORK), flush=True)


if __name__ == "__main__":
    from ..cpu_budget import reserve
    with reserve("pc_card", BOUND+15, 4):
        run()
