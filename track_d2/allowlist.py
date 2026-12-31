"""Request only the published v2 training blob IDs. No checkout, tree or split listing."""
import argparse
from hashlib import sha1
import json
from pathlib import Path
import subprocess
from .corpus import sha

MANIFEST = '68bfe91ffb37a8c62cf0b7beef5efc77f95815118524fc8979f1e08c36e1a8cc'
ORIGIN = 'https://github.com/leanprover-community/mathlib4.git'


def inputs(manifest):
    if sha(manifest) != MANIFEST:
        raise ValueError('trace manifest drift')
    return json.loads(manifest.read_bytes())['inputs']


def fetch(manifest, dest):
    rows = inputs(manifest)
    dest.mkdir(mode=0o700)
    subprocess.run(['git', 'init', '--bare', '-q', str(dest)], check=True)
    ids = sorted({oid for _, oid, _ in rows})
    subprocess.run(['git', '-C', str(dest), 'fetch', '--no-tags', '--no-write-fetch-head',
                    '--no-auto-maintenance', '--stdin', ORIGIN],
                   input=''.join(s+'\n' for s in ids), text=True, check=True, timeout=300)
    print('requested', len(ids))


def sources(manifest, dest):
    with subprocess.Popen(['git', '-C', str(dest), 'cat-file', '--batch'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for path, oid, _ in inputs(manifest):
            proc.stdin.write((oid+'\n').encode())
            proc.stdin.flush()
            received, kind, size = proc.stdout.readline().decode().split()
            if received != oid or kind != 'blob':
                raise ValueError('missing blob')
            raw = proc.stdout.read(int(size))
            if proc.stdout.read(1) != b'\n' or sha1(f'blob {size}\0'.encode()+raw).hexdigest() != oid:
                raise ValueError('blob drift')
            yield path, oid, raw.decode()
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('blob reader failed')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('manifest', type=Path)
    p.add_argument('dest', type=Path)
    a = p.parse_args()
    fetch(a.manifest, a.dest)
