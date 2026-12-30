#!/usr/bin/env python3
"""Learning pilots: teacher-forced NLL per tactic character (+EOS) of a run dir on fixed dev-split samples.
Samples: 2,000 rows each of /tmp/lvr-spongn/learnpilots/dev_all.jsonl.gz and dev_atom.jsonl.gz, random.Random(7).
Optional r list (pilot 2 diagnostics): NLL at each test-time depth r, plus the fixed-point residual
||s_{t+1} - s_t|| / ||s_t|| over core iterations and the greedy-agreement share between r and r+1 on 200 rows.
Optional --em r1,...: greedy exact match (whitespace-exact tactic) at each listed r on the same 200 dev ALL rows.
Usage: lp_nll.py RUN_DIR [r1,r2,...] [--resid R] [--agree r1,r2,...] [--em r1,...]  -> JSON on stdout (aggregates only)."""
import gzip, json, random, sys
from pathlib import Path
import torch
import torch.nn.functional as F
sys.path.insert(0, str(Path(__file__).resolve().parent))
run = Path(sys.argv[1]); rspec = json.loads((run / 'result.json').read_text())['spec']
sys.argv = [sys.argv[0], json.dumps(rspec)] + sys.argv[2:]   # train_tacgen reads argv[1] at import
import train_tacgen as TG  # noqa: E402
if rspec.get('lp_inj') or rspec.get('lp_K'):
    import lp_depth  # noqa: F401,E402

LP = Path('/tmp/lvr-spongn/learnpilots')
args = sys.argv[2:]
rs = [int(x) for x in args[0].split(',')] if args and not args[0].startswith('--') else [None]
resid_r = int(args[args.index('--resid') + 1]) if '--resid' in args else None
agree = [int(x) for x in args[args.index('--agree') + 1].split(',')] if '--agree' in args else []
em_rs = [int(x) for x in args[args.index('--em') + 1].split(',')] if '--em' in args else []
dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
vocab = json.loads((run / 'vocab.json').read_text()); inv = {i: c for c, i in vocab.items()}
m = TG.model_from_spec(rspec, len(vocab) + 4, vocab).to(dev)
m.load_state_dict(torch.load(run / 'weights.pt', map_location=dev)); m.eval()


def sample(fn, n=2000):
    rows = []
    with gzip.open(LP / fn, 'rt') as f:
        for line in f:
            r = json.loads(line); rows.append((r['goal'], r['tactic']))
    return random.Random(7).sample(rows, min(n, len(rows)))


S = {'dev_all': sample('dev_all.jsonl.gz'), 'dev_atom': sample('dev_atom.jsonl.gz')}
out = {'run': run.name, 'nll_char': {}}


@torch.no_grad()
def nll(rows):
    exs = sorted([TG.encode(g, t, vocab) for g, t in rows], key=lambda e: len(e[0]))
    tot = 0.0; chars = sum(len(t) + 1 for _, t in rows)
    for i in range(0, len(exs), 32):
        ids, tgt = TG.batchify(exs[i:i + 32], dev)
        with torch.autocast(dev.type, dtype=torch.bfloat16, enabled=dev.type == 'cuda'):
            lg = m(ids).float()
        tot += float(F.cross_entropy(lg.view(-1, lg.shape[-1]), tgt.view(-1), ignore_index=-100, reduction='sum'))
    return tot / chars


r0 = getattr(m, 'r_eval', None)
for r in rs:
    if r is not None:
        m.r_eval = r
    out['nll_char'][str(r if r is not None else r0)] = {k: round(nll(v), 5) for k, v in S.items()}
if resid_r and m.loop:                                   # fixed-point residual over core iterations, fp32
    m.r_eval = resid_r; acc = [0.0] * resid_r; n = 0
    hook_x = []
    a, nb = m.loop['pre'], m.loop['core']
    with torch.no_grad():
        exs = [TG.encode(g, t, vocab) for g, t in S['dev_all'][:200]]
        for i in range(0, len(exs), 20):
            ids, _ = TG.batchify(exs[i:i + 20], dev)
            keep = ids != TG.PAD
            x = m.emb(ids); bl = list(m.blocks)
            for b in bl[:a]:
                x = b(x, m.rope)
            e = x
            for t in range(resid_r):
                if getattr(m, 'inj', None) is not None:
                    y = m.inj(torch.cat([x, e], -1))
                else:
                    y = x
                for b in bl[a:a + nb]:
                    y = b(y, m.rope)
                y = m.loop_ln(y)
                num = (y - x).norm(dim=-1); den = x.norm(dim=-1).clamp_min(1e-6)
                acc[t] += float((num / den)[keep].mean()); x = y
            n += 1
    out['resid_r'] = resid_r; out['resid'] = [round(v / n, 5) for v in acc]
if agree:                                                # greedy agreement r vs r+1 on 200 dev ALL goals
    goals = [g for g, _ in S['dev_all'][:200]]; ag = {}
    for r in agree:
        m.r_eval = r; o1 = TG.greedy_batch(m, goals, vocab, inv, dev)
        m.r_eval = r + 1; o2 = TG.greedy_batch(m, goals, vocab, inv, dev)
        ag[str(r)] = round(sum(a == b for a, b in zip(o1, o2)) / len(goals), 4)
    out['greedy_agree_r_r1'] = ag
if em_rs:                                                # greedy exact match by depth on 200 dev ALL rows
    rows = S['dev_all'][:200]; goals = [g for g, _ in rows]; em = {}
    for r in em_rs:
        m.r_eval = r; o = TG.greedy_batch(m, goals, vocab, inv, dev)
        em[str(r)] = round(sum(a == t for a, (_, t) in zip(o, rows)) / len(rows), 4)
    out['greedy_em'] = em
print(json.dumps(out))
