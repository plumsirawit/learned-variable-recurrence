"""Pinned public upstream sample. Never execute a dataset's loader or Lean programs."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
from .control import ROOT,start,atomic,blocked

DEST=ROOT/'external'
MANIFEST=Path('reports/track_d/datasets/external-v1.json')


def check(r,path):
    if path.is_symlink() or path.stat().st_size!=r['bytes']:
        raise ValueError('length mismatch')
    data=path.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if r['sha256']:
        if digest!=r['sha256']:
            raise ValueError('bad LFS identity')
    elif hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=r['blob']:
        raise ValueError('bad Git identity')
    return digest


def fetch(records):
    if sum(r['bytes'] for r in records)>185000000:
        raise ValueError('download ceiling')
    for r in records:
        if blocked():
            raise SystemExit('paused')
        repo,rev,rel=(r[k] for k in ('repo','revision','path'))
        if ('..' in repo+rel or not re.fullmatch(r'[\w.-]+/[\w.-]+',repo)
            or not re.fullmatch('[a-f0-9]{40}',rev) or not re.fullmatch(r'(data/)?[\w.-]+',rel)):
            raise ValueError('bad path')
        path=DEST/repo/rev/rel
        path.parent.mkdir(exist_ok=True,parents=True)
        if not path.exists():
            tmp=path.with_suffix('.part')
            url=f'https://huggingface.co/datasets/{repo}/resolve/{rev}/{rel}'
            t=time.monotonic()
            subprocess.run(['curl','--proto','=https','--proto-redir','=https','--max-time','180',
                            '--max-filesize',str(max(65536,r['bytes'])),'--retry','2','-fsSL',url,'-o',tmp],check=True)
            check(r,tmp)
            os.replace(tmp,path)
            print(repo,rel,r['bytes'],round(time.monotonic()-t,3),flush=True)
        check(r,path)


if __name__=='__main__':
    start()
    os.umask(0o077)
    fetch(json.loads(MANIFEST.read_text()))
