#!/usr/bin/env python3
"""Learning pilots (director aea628e6): train a TacGen model with scripts/train_tacgen.py UNCHANGED, except that the
data loader reads a learning-pilot view (scripts/lp_views.py) and runs live under /tmp/lvr-spongn/learnpilots/runs.

Spec JSON = train_tacgen spec plus "view": "all" | "atom" (train file /tmp/lvr-spongn/learnpilots/train_<view>.jsonl.gz).
The in-training dev NLL always uses dev_all (identical for every arm). Vocabulary: the historical 433-character
alphabet (runs_m4/vocab.json), copied into the run root. Optional "lp_inj"/"lp_K" (pilot 2) load scripts/lp_depth.py.
Usage: lp_train.py '<spec json>'"""
import gzip, json, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
SPEC = json.loads(sys.argv[1])
import train_tacgen as TG  # noqa: E402  (reads the same sys.argv[1] spec at import)

LP = Path('/tmp/lvr-spongn/learnpilots')
TG.ROOT = LP / 'runs'; TG.ROOT.mkdir(parents=True, exist_ok=True)
if not (TG.ROOT / 'vocab.json').exists():
    shutil.copy('/tmp/lvr-spongn/runs_m4/vocab.json', TG.ROOT / 'vocab.json')


def load(split, track, premises=None, k=16, strict=False):
    fn = LP / (f"train_{SPEC['view']}.jsonl.gz" if split == 'train' else 'dev_all.jsonl.gz')
    out = []
    with gzip.open(fn, 'rt') as f:
        for line in f:
            r = json.loads(line)
            out.append((r['goal'], r['tactic']))
    return out


TG.load = load
if SPEC.get('lp_inj') or SPEC.get('lp_K'):
    import lp_depth  # noqa: F401  (registers the pilot-2 model family in TG.model_from_spec)
TG.main()
