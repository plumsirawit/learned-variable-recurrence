"""Machine-local admission for independent single-threaded CPU verifiers."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import threading
import time
from .control import ROOT, blocked

SHARED=ROOT/'lean-throughput'
RESERVED={30,31,32,33,94,95,96,97}


def available():
    text=Path('/proc/meminfo').read_text()
    return int(next(r for r in text.splitlines() if r.startswith('MemAvailable:')).split()[1])/1048576


def profile():
    if os.environ.get('LVR_D_CPU_POOL')!='1':
        return None
    record=json.loads((SHARED/'profile.json').read_text())
    n=record['workers']
    cpus=set(record['cpus'])
    if (type(n)!=int or not 1<=n<=96 or not 0<len(cpus)<=120 or cpus&RESERVED or
        any(type(c)!=int for c in cpus) or not cpus.issubset(range(128)) or n>len(cpus)):
        raise ValueError('unsafe worker profile')
    return n,cpus


@contextmanager
def permit(n,folder):
    # Slots are released by the kernel even after an interrupted parent.
    idx=threading.get_native_id()%n
    while True:
        if blocked():
            raise SystemExit('paused')
        if available()>40:
            for j in range(n):
                path=folder/f'worker-{(idx+j)%n}.lock'
                with path.open('ab') as f:
                    try:
                        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:
                        continue
                    try:
                        yield
                    finally:
                        fcntl.flock(f,fcntl.LOCK_UN)
                    return
        time.sleep(.1)


class LeanPool(ThreadPoolExecutor):
    """Restrict only the verifier worker threads. Parent inference stays pinned."""

    def __init__(self,max_workers):
        self.limits=profile()
        if self.limits is None:
            super().__init__(max_workers=max_workers)
        else:
            n,cpus=self.limits
            self.folder=SHARED/'slots'
            self.folder.mkdir(mode=0o700,exist_ok=True)
            super().__init__(max_workers=n,initializer=os.sched_setaffinity,initargs=(0,cpus))

    def submit(self,fn,/,*args,**kwargs):
        if self.limits is None:
            return super().submit(fn,*args,**kwargs)
        def run():
            with permit(self.limits[0],self.folder):
                return fn(*args,**kwargs)
        return super().submit(run)
