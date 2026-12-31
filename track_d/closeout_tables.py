"""Project existing final reports onto shareable aggregate fields only.

No model loading, corpus access, panel reconstruction or new scoring.
Run from the engineering clone with the originals in its parent directory.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
DEST = Path(__file__).resolve().parents[1] / 'reports/track_d/evidence'


def read(name):
    data = (ROOT/name).read_bytes()
    digests[name] = hashlib.sha256(data).hexdigest()
    return json.loads(data)


def select(d, names):
    return {k: d[k] for k in names.split()}


def metrics(d):
    # No per-site wins, generated text, prompts, records or filenames.
    out = select(d, 'arms')
    for k, a in out['arms'].items():
        if 'counts' in a:
            out['arms'][k] = select(a, 'counts raw audit')
        else:
            out['arms'][k] = select(a, 'raw audit strict strict_new metrics')
            for curve in ('train', 'curve'):
                if curve in a:
                    out['arms'][k][curve] = select(a[curve], 'stages initial speed params peak positions')
    for k in ('cross', 'effects', 'tests', 'hashes'):
        if k in d:
            out[k] = d[k]
    return out


def export(key):
    if key == 'E53':
        d = read('exposure/report.json')
        return {p: {s: metrics(a) for s, a in v.items()} for p, v in d.items()}
    if key == 'E57':
        d = select(read('deferred/report.json'), 'base portfolio tests aggregate arms')
        for v in d['arms'].values():
            for a in [v, *v['seeds']]:
                assert len(a.pop('wins')) == a['count']
            v['opening_count'] = len(v.pop('openings'))
        return d
    if key == 'E59a':
        return {f'{w}-{s}': metrics(read(f'exposure/densecheck-{w}-{s}.json'))
                for s in (29, 41) for w in ('pilot', 'large')}
    if key == 'E59b':
        return {s: {p: metrics(a) for p, a in read(f'transfer-peak/tailrate-{s}.json').items()}
                for s in (29, 41)}
    if key == 'E61':
        return dict(combined=read('fresh/combined.json'),
                    policies={f'{w}-{s}': read(f'fresh/verified-{w}-{s}.json')['stats']
                              for s in (29, 41) for w in ('pilot', 'large')})
    raise ValueError(key)


if __name__ == '__main__':
    for key in sys.argv[1:]:
        digests = {}
        output = dict(aggregates=export(key), inputs=digests)
        data = json.dumps(output, sort_keys=True, allow_nan=False, indent=1) + '\n'
        path = DEST / (key+'.json')
        if path.exists():
            if path.read_text() != data:
                raise ValueError('existing table differs ' + key)
        else:
            with path.open('x') as f:
                f.write(data)
