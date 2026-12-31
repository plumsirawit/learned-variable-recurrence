"""Download only pinned official checkpoint files into a private directory."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path('/tmp/lvr-spongn/track-d')
REVS = {'Distill': '332e8a5259d1bdfda19d7c7f339f30804813cd3a',
        'RL': '43bb4da0e81cc9660057ced0025056eb031c6039'}


def get(url, path):
    subprocess.run(['curl', '-fsSL', '--proto', '=https', '--retry', '2', '--max-time', '600',
                    url, '-o', path], check=True)


def download(kind, rev):
    repo = 'project-numina/Kimina-Prover-' + kind + '-0.6B'
    dest = ROOT / kind
    dest.mkdir(exist_ok=True)
    meta = ROOT / (kind + '.json')
    if not meta.exists():
        get(f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true', meta)
    info = json.loads(meta.read_text())
    if (info['id'], info['sha'], info['cardData']['license']) != (repo, rev, 'apache-2.0'):
        raise ValueError('metadata mismatch')
    for item in sorted(info['siblings'], key=lambda x: x['size']):
        name = item['rfilename']
        if Path(name).name != name or not name.endswith(('.md', '.json', '.txt', '.safetensors')):
            continue
        target = dest / name
        path = target if target.exists() else dest / (name + '.partial')
        if path != target:
            get(f'https://huggingface.co/{repo}/resolve/{rev}/{name}', path)
        with path.open('rb') as f:
            sha = hashlib.file_digest(f, 'sha256').hexdigest()
        if 'lfs' in item:
            valid = sha == item['lfs']['sha256']
        else:
            valid = hashlib.sha1(f"blob {item['size']}\0".encode() + path.read_bytes()).hexdigest() == item['blobId']
        if path.stat().st_size != item['size'] or not valid:
            raise ValueError(name)
        path.replace(target)
        print(kind, name, sha, flush=True)


if __name__ == '__main__':
    for kind, rev in REVS.items():
        download(kind, rev)
