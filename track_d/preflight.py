"""Compile the unchanged Valid fixtures for compatibility only. No proof credit."""
import json
import os
import subprocess
import tempfile
import time
from .control import ROOT, start, blocked, atomic
from .mixed import manifest
from .verify import LEAN, LIBS


def main():
    start()
    results = []
    for p in manifest():
        if blocked():
            return
        begin=time.monotonic()
        with tempfile.NamedTemporaryFile('wb',dir=ROOT,suffix='.lean') as f:
            f.write(p.read_bytes())
            f.flush()
            r = subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1',f.name],
                               env=dict(os.environ,LEAN_PATH=LIBS),text=True,capture_output=True,timeout=45)
        log=r.stdout+r.stderr
        ok = r.returncode==0 and 'sorry' in log
        print(p.stem,ok)
        results.append(dict(name=p.stem,compatible=ok,output=log[:800],seconds=time.monotonic()-begin))
    atomic(ROOT/'compat.json',json.dumps(results,indent=2))


if __name__=='__main__':
    main()
