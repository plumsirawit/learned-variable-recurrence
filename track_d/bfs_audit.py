"""Verify every local teacher artifact against one pinned public Hub revision."""
import hashlib
import json
from .control import ROOT, SHARED, start, blocked, atomic

REVISION='533d59fc6b5e04ae6e2c25f1d88cf921061169d0'
MODEL=SHARED/'models/BFS-Prover-V2-7B'


def verify():
    data=json.loads((ROOT/'bfs-card.json').read_text())
    if (data['sha']!=REVISION or data['cardData']['license']!='apache-2.0' or
            data['id']!='ByteDance-Seed/BFS-Prover-V2-7B'):
        raise ValueError('unexpected model card')
    files={f['rfilename']:f for f in data['siblings'] if f['rfilename']!='.gitattributes'}
    if set(files)!={f.name for f in MODEL.iterdir() if f.is_file() and f.name!='.gitattributes'}:
        raise ValueError('file list mismatch')
    hashes={}
    for name,r in files.items():
        path=MODEL/name
        if path.is_symlink() or path.stat().st_size!=r['size']:
            raise ValueError(name)
        git=hashlib.sha1(f"blob {r['size']}\0".encode())
        sha=hashlib.sha256()
        with path.open('rb') as f:
            while block:=f.read(2**20):
                if blocked():
                    raise SystemExit('interrupted')
                sha.update(block)
                if 'lfs' not in r:
                    git.update(block)
        actual,expected=(sha.hexdigest(),r['lfs']['sha256']) if 'lfs' in r else (git.hexdigest(),r['blobId'])
        if actual!=expected:
            raise ValueError('digest mismatch '+name)
        hashes[name]=sha.hexdigest()
    return dict(revision=REVISION,license='apache-2.0',sha256=hashes)


if __name__=='__main__':
    start()
    result=verify()
    atomic(ROOT/'bfs-verified.json',json.dumps(result,indent=2))
    print('verified',len(result['sha256']),result['revision'])
