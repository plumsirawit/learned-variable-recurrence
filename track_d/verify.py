"""Fail closed on the small D0 pilot. Compile only a restricted tactic language."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time

from .control import ROOT, SHARED, atomic, blocked, start
from .kimina import panel

LEAN = SHARED / 'elan/toolchains/leanprover--lean4---v4.37.0-rc2/bin/lean'
PACKAGES = SHARED / 'lean/prover/.lake/packages'
LIBS = os.pathsep.join(str(p) for p in sorted(PACKAGES.glob('*/.lake/build/lib/lean')))
AXIOMS = {'propext', 'Classical.choice', 'Quot.sound'}
TACTIC = re.compile(r'(?:norm_num|decide|rfl|simp|ring|omega|aesop|grind|trivial)(?: *\[(?:Nat\.factorial|Nat\.mod_eq_of_lt)\])?')


def extract(text, src):
    # Same last Lean fence rule as wholeproof_eval. Never execute generated headers.
    blocks = re.findall(r'```lean4?\s*\n(.*?)```', text, re.S)
    if not blocks:
        return 'no_code', None
    stmt = src[src.index('theorem '):].removesuffix('sorry').strip()
    code = re.sub(r'--[^\n]*', '', blocks[-1])
    if '/-' in code or len(re.findall(r'\btheorem\b', code)) != 1:
        return 'unsupported_structure', None
    m = re.search(r'^\s*(theorem\s+.*?:=\s*by)\b(.*)\Z', code, re.M | re.S)
    if not m or m[1].split() != stmt.split():
        return 'statement_changed', None
    tactics = [s.strip() for s in m[2].splitlines() if s.strip()]
    if not tactics or not all(TACTIC.fullmatch(t) for t in tactics):
        return 'unsupported_body', None
    return 'candidate', '\n  '.join(tactics)


def check(src, name, proof):
    if blocked():
        raise SystemExit('stopped')
    if not re.fullmatch(r'\w+', name) or not src.rstrip().endswith('by sorry'):
        raise ValueError('invalid source')
    code = src.rstrip().removesuffix('sorry') + '\n  ' + proof + '\n#print axioms ' + name + '\n'
    t = time.monotonic()
    with tempfile.NamedTemporaryFile('w', dir=ROOT, suffix='.lean') as f:
        f.write(code)
        f.flush()
        try:
            r = subprocess.run(['prlimit', '--as=34359738368', '--', LEAN, '-j1', f.name],
                               env=dict(os.environ, LEAN_PATH=LIBS), text=True, capture_output=True, timeout=45)
            log = r.stdout + r.stderr
            m = re.fullmatch(r"'" + re.escape(name) + r"' (?:does not depend on any axioms|depends on axioms: \[([^\]]+)\])", log.strip())
            ok = r.returncode == 0 and m and (not m[1] or set(m[1].split(', ')) <= AXIOMS)
            why = 'verified' if ok else 'lean_error' if r.returncode else 'uncertified'
        except subprocess.TimeoutExpired:
            why, log = 'timeout', ''
    return dict(why=why, seconds=time.monotonic()-t, log=log[:1200])


def main():
    start()
    for kind in ['norm_num', 'decide', 'Distill', 'RL']:
        source = ROOT / ('cpu-' + kind + '.json')
        if kind in ('Distill', 'RL') and not source.exists():
            continue
        data = json.loads(source.read_text())['rows'] if source.exists() else None
        for i, p in enumerate(panel()):
            out = ROOT / f'check-{kind}-{p.stem}.json'
            if out.exists():
                continue
            src = p.read_text().strip()
            if data is None:
                why, proof = 'candidate', kind
            else:
                row = data[i]
                if row['name'] != p.stem or row['sha256'] != hashlib.sha256(p.read_bytes()).hexdigest():
                    raise ValueError('source mismatch')
                why, proof = extract(row['text'], src)
            result = check(src, p.stem, proof) if proof else dict(why=why, seconds=0)
            print(kind, p.stem, result)
            atomic(out, json.dumps(dict(result, proof=proof)))


if __name__ == '__main__':
    main()
