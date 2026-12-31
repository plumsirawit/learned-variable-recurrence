"""CPU-only, no optimizer, no data. Argument is the patched Pilot 1 scripts directory."""
import hashlib
import json
from pathlib import Path
import random
import sys

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(sys.argv[1]).resolve())]
import torch
from config import fit
import train_tacgen as tg
import kv_decode as kv
from r1_metrics import draw, N, STEPS, EXPECTED


def model(arm, seed):
    torch.manual_seed(seed)
    tg.GOAL_MAX = 1200
    return tg.model_from_spec(fit(arm, seed), 437)


def check(seed):
    t, u = (model(arm, seed) for arm in ("tied", "untied"))
    ids = torch.randint(4, 437, (3, 19))
    tgt = torch.randint(0, 437, (3, 19))
    tgt[:, :9] = -100
    for m, size in [(t, 4), (u, 8)]:
        assert m.emb.weight is m.head.weight and m.block_apps() == 8
        assert len({id(b) for b in m.block_seq()}) == len(m.blocks) == size
        assert len({p.data_ptr() for b in m.blocks for p in b.parameters()}) == sum(
            len(list(b.parameters())) for b in m.blocks)
        apps = kv._apps(m)
        assert [i for i,b in enumerate(apps) if b is None] == [3, 6, 9]
        assert [b for b in apps if b is not None] == m.block_seq()
    y, z = t(ids), u(ids)
    torch.testing.assert_close(y, z, atol=0, rtol=0)
    for logits in (y, z):
        torch.nn.functional.cross_entropy(logits.flatten(0, 1), tgt.flatten()).backward()
    errors = []
    remaining = dict(u.named_parameters())
    for name, p in t.named_parameters():
        matches = [name]
        if name.startswith("blocks."):
            _, i, field = name.split(".", 2)
            inds = [[0], [1,3,5], [2,4,6], [7]][int(i)]
            matches = [f"blocks.{j}.{field}" for j in inds]
        ps = [remaining.pop(k) for k in matches]
        assert all(torch.equal(p, q) and p.data_ptr() != q.data_ptr() for q in ps)
        grad = sum(q.grad for q in ps)
        torch.testing.assert_close(p.grad, grad, atol=2e-6, rtol=1e-5)
        errors.append(float((p.grad - grad).abs().max()))
    assert not remaining
    cache_errors = []
    with torch.no_grad():
        for m in (t, u, u):
            m.eval()
            if len(cache_errors) == 2:
                m.blocks[5].f2.weight.mul_(0.5)
                assert not torch.equal(m(ids), y)
            a, cache = kv.forward_cached(m, ids[:, :-1], 0, None)
            b, _ = kv.forward_cached(m, ids[:, -1:], 18, cache)
            actual = torch.stack((a, b), dim=1)
            ref = m(ids)[:, -2:]
            torch.testing.assert_close(actual, ref, atol=2e-5, rtol=1e-5)
            cache_errors.append(float((actual-ref).abs().max()))
    rng, legacy = random.Random(seed), random.Random(seed)
    digest = hashlib.sha256()
    for _ in range(STEPS):
        assert draw(rng, digest) == [legacy.choice(range(N)) for _ in range(64)]
    assert digest.hexdigest() == EXPECTED[seed]
    print(json.dumps(dict(seed=seed, params=[sum(p.numel() for p in m.parameters()) for m in (t, u)],
                          initial_max=0, grad_max=max(errors), cache_max=max(cache_errors),
                          row_sha256=digest.hexdigest())))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("checks require assertions")
    for seed in (1, 2):
        check(seed)
