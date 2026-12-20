"""Private, exact FP32 E14 inference-only files. No network or remote commands."""
import os
from pathlib import Path
import torch
from .control import ROOT, start, blocked, atomic
from .data import sha
from .model import Config, Decoder

NAMES=('wide-T-10','capacity-large-17-10','capacity-reference-29-10','capacity-large-29-10',
       'wide-T-3','capacity-large-17-3','capacity-reference-29-3','capacity-large-29-3')
OUT=ROOT/'e14-science'
MANIFEST=Path('reports/track_d/artifacts.sha256')


def original(path):
    expected={line.split()[0] for line in MANIFEST.read_text().splitlines()
              if line.endswith('  '+path)}
    if len(expected)!=1 or sha((ROOT/path).read_bytes()) not in expected:
        raise ValueError('source digest mismatch '+path)


def export(name):
    path=name+'/last.pt'
    original(path)
    state=torch.load(ROOT/path,weights_only=True,map_location='cpu')
    step=state['stats']['step']
    if (step!=12000 or step!=state['spec']['steps'] or state['stats']['contended'] or
        state['spec']['alphabet']!=sha((ROOT/'alphabet.json').read_bytes())):
        raise ValueError('unexpected training state')
    payload=dict(model=state['model'],spec=dict(config=state['spec']['config'],steps=step),
                 stats=dict(step=step,contended=False))
    dest=OUT/path
    dest.parent.mkdir(exist_ok=True,mode=0o700)
    if not dest.exists():
        tmp=dest.with_suffix('.tmp')
        torch.save(payload,tmp)
        os.replace(tmp,dest)
    got=torch.load(dest,weights_only=True,map_location='cpu')
    if (set(got)!=set(payload) or got['spec']!=payload['spec'] or got['stats']!=payload['stats']
        or set(got['model'])!=set(payload['model'])):
        raise ValueError('output changed')
    for k,v in got['model'].items():
        if v.dtype!=torch.float32 or not torch.equal(v,state['model'][k]):
            raise ValueError('weight mismatch')
    model=Decoder(Config(**got['spec']['config']))
    model.load_state_dict(got['model'],strict=True)
    return path


def main():
    start()
    os.umask(0o077)
    OUT.mkdir(exist_ok=True,mode=0o700)
    original('alphabet.json')
    path=OUT/'alphabet.json'
    if not path.exists():
        path.write_bytes((ROOT/'alphabet.json').read_bytes())
    if path.read_bytes()!=(ROOT/'alphabet.json').read_bytes():
        raise ValueError('alphabet drift')
    paths=['alphabet.json']
    for name in NAMES:
        if blocked():
            raise SystemExit('stopped')
        paths.append(export(name))
    digests={rel:sha((OUT/rel).read_bytes()) for rel in paths}
    if {str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file()}!=set(paths):
        raise ValueError('unexpected export files')
    atomic(ROOT/'e14-science.sha256',''.join(f'{h}  {rel}\n' for rel,h in digests.items()))
    print(len(paths),sum((OUT/p).stat().st_size for p in paths),flush=True)


if __name__=='__main__':
    main()
