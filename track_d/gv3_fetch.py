"""E60. Fetch only the pinned training shards and required provenance documents."""
import hashlib
import json
import os
import subprocess
import sys
from .control import ROOT,start,blocked,atomic

OUT=ROOT/'external/gv3'
HF='PrincetonPLI/Goedel-Prover-V3-train'
REV='2205e193110016515f81a5a799e2526910159add'
CODE='9157fcfd789d2ab56a28d643e30dac4bda208489'
FILES={
    'README.md':(6903,'e3c85dcf2dc284ec4fd58fb10732a81c55ef0b1e'),
    'ATTRIBUTION.md':(47245,'e7cbce8263cb11e0877191b1289da57821c8e924'),
    'iter1/train.parquet':(214711041,'2b9a3280c5fdc95a6c6fe5a8a0bf475f149f479c82fd157f7ce14bafe7e4a16d'),
    'iter2/train.parquet':(375733632,'94428e3cfd49a97f81c8dd8d6c565d038ae3cb1aa5d6742bf7ed7ef2adab4e2c')
}


def check(path,name):
    n,s=FILES[name]
    if path.stat().st_size!=n:
        raise ValueError('length drift')
    h=hashlib.sha256() if len(s)==64 else hashlib.sha1(f'blob {n}\0'.encode())
    with path.open('rb') as f:
        while b:=f.read(4<<20):
            if blocked():
                raise SystemExit('paused')
            h.update(b)
    if h.hexdigest()!=s:
        raise ValueError('identity drift')
    return path


def local(name):
    return check(OUT/name.replace('/','-'),name)


def fetch(name):
    if blocked():
        raise SystemExit('paused')
    dest=OUT/name.replace('/','-')
    if not dest.exists():
        tmp=dest.with_suffix('.partial')
        subprocess.run(['curl','-q','-fsSL','--proto','=https','--proto-redir','=https','--max-time','180',
            '--max-filesize',str(FILES[name][0]+65536),'-o',str(tmp),
            f'https://huggingface.co/datasets/{HF}/resolve/{REV}/{name}'],check=True)
        os.replace(check(tmp,name),dest)
    print(name,local(name).stat().st_size,flush=True)


if __name__=='__main__':
    start()
    OUT.mkdir(exist_ok=True,parents=True)
    count={'pilot':3,'both':4}[sys.argv[1]]
    for name in list(FILES)[:count]:
        fetch(name)
    atomic(OUT/f'manifest-{count}.json',json.dumps(dict(repo=HF,revision=REV,code=CODE,
        files=dict(list(FILES.items())[:count])),indent=2))
