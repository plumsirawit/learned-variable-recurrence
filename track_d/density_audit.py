"""Check E19 paired exposure on CPU before committing accelerator time."""
import torch
from .control import start, blocked
from .density_fit import inputs, new_runs
from .density_data import ARMS, SEEDS, PHASE
from .train import PAD


def audit(seed):
    meta,bundle = inputs(seed,'cpu')
    d,ids = bundle['data'],bundle['draws']
    for j in range(0,PHASE,32):
        if blocked():
            raise SystemExit('stopped')
        part = {a:d[ids[a][j:j+32]] for a in ARMS}
        cnt = {a:r[:,:,1].ne(-100).sum((1,2)) for a,r in part.items()}
        assert torch.equal(cnt['T'],cnt['S'])
        assert torch.equal(cnt['G'],part['G'][:,:,0].ne(PAD).sum((1,2)))
        for a,b in ('TG','SC'):
            assert torch.equal(part[a][:,:,0],part[b][:,:,0])
            y,z = part[a][:,:,1],part[b][:,:,1]
            assert torch.where(y.ne(-100),y,z).equal(z)
        for a in 'CRH':
            assert cnt[a].eq(32*512).all()
            assert part[a][:,:,0,1:].equal(part[a][:,:,1,:-1])
    for a in ARMS:
        assert ids[a][PHASE:].equal(ids['T'][PHASE:])
    assert len(new_runs(seed))==(4 if seed==17 else 6)
    assert ids['R'][:PHASE].unique().numel()*4==ids['C'][:PHASE].unique().numel()
    print(seed,meta['sha256'],'verified')


if __name__=='__main__':
    start()
    for seed in SEEDS:
        audit(seed)
