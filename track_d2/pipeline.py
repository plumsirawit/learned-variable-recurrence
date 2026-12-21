"""Private asynchronous manifest smoke. No untrusted strings are executed by Lean."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import time

import torch
from track_d.model import Decoder
from .train import FORMAL, shape
from .pack import BOS, RESPONSE, EOS, TOK, tokenizer
from .corpus import sha

STATEMENT = ' (x : Nat) : x = x := by '
CHOICES = ('rfl', 'exact Eq.refl x')
BAD = 'exact True.intro'


def key(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def queue(path):
    db = sqlite3.connect(path, timeout=30)
    db.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, spec TEXT, result TEXT)')
    return db


def submit(path, spec):
    with queue(path) as db:
        db.execute('INSERT OR IGNORE INTO jobs VALUES(?,?,NULL)', (key(spec), json.dumps(spec)))
    return key(spec)


def run_one(path, lean):
    """Single consumer. A crash before commit permits exact replay."""
    with queue(path) as db:
        row = db.execute('SELECT id,spec FROM jobs WHERE result IS NULL ORDER BY rowid LIMIT 1').fetchone()
        if row is None:
            return False
        uid, raw = row
        spec = json.loads(raw)
        action = spec['action']
        if (key(spec) != uid or action not in (*CHOICES, BAD) or spec['statement'] != STATEMENT
                or spec['compiler'] != sha(lean)):
            raise ValueError('untrusted request')
        checks = []
        for name in ['d2', 'd2_fresh']:
            src = f'theorem {name}{STATEMENT}{action}\n#print axioms {name}\n'
            res = subprocess.run([lean, '-j1', '--stdin'], input=src, text=True, capture_output=True, timeout=30)
            valid = (res.returncode == 0 and not res.stderr and
                     res.stdout.strip() == f"'{name}' does not depend on any axioms")
            if not valid and not (res.returncode == 1 and 'error:' in res.stdout and
                                  'mismatch' in res.stdout.lower()):
                raise RuntimeError('unexpected Lean diagnostic')
            checks.append(dict(script=key(src), valid=valid, output=key(res.stdout+res.stderr)))
        if checks[0]['valid'] != checks[1]['valid']:
            raise ValueError('inconsistent')
        db.execute('UPDATE jobs SET result=? WHERE id=? AND result IS NULL', (json.dumps(checks), uid))
    return True


@torch.inference_mode()
def generate(checkpoint, tok_path):
    digest = sha(checkpoint)
    if digest != checkpoint.with_suffix('.sha256').read_text().strip():
        raise ValueError('uncommitted checkpoint')
    state = torch.load(checkpoint, weights_only=True, map_location='cpu')
    if state['spec']['tokenizer'] != TOK or state['spec']['source'] != FORMAL:
        raise ValueError('lineage')
    tok = tokenizer(tok_path)
    model = Decoder(shape(2048)).eval()
    model.load_state_dict(state['model'])
    # Synthetic file-generation interface. Greedy constrained to two fixed trusted strings.
    prompt = [BOS, *tok.encode('theorem d2'+STATEMENT).ids, RESPONSE]
    allowed = [tok.encode(t).ids+[EOS] for t in CHOICES]
    out = []
    while not out or out[-1] != EOS:
        choices = sorted({s[len(out)] for s in allowed if s[:len(out)] == out})
        logits = model(torch.tensor([prompt+out]), last=True)
        out.append(choices[int(logits[0, choices].argmax())])
    return dict(checkpoint=digest, step=state['step'], action=tok.decode(out[:-1]),
                tokenizer=TOK, sampler='closed-v1', input_digest=key(prompt))


def main(db, lean, checkpoint, tok_path):
    start = time.monotonic()
    spec = dict(compiler=sha(lean), statement=STATEMENT, population='synthetic-smoke')
    negative = submit(db, dict(spec, action=BAD, sampler='negative'))
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(run_one, db, lean)
        positive = submit(db, dict(spec, **generate(checkpoint, tok_path)))
        pending.result()
        while pool.submit(run_one, db, lean).result():
            pass
    with queue(db) as conn:
        for uid, expected in [(negative, False), (positive, True)]:
            result = conn.execute('SELECT result FROM jobs WHERE id=?', (uid,)).fetchone()[0]
            if [r['valid'] for r in json.loads(result)] != [expected]*2:
                raise ValueError('wrong verdict')
    print(json.dumps(dict(checkpoint=sha(checkpoint), compiler=spec['compiler'], jobs=[negative, positive],
                          passed=True, seconds=time.monotonic()-start)))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('db', 'lean', 'checkpoint', 'tok_path'):
        p.add_argument(name, type=Path)
    main(**vars(p.parse_args()))
