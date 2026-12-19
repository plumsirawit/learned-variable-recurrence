"""One-shot supervised policy screen in original Mathlib source prefixes."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import resource
import subprocess
import sys
import tempfile
import time

from .control import ROOT, SHARED, atomic, blocked, start
from .data import MATHLIB, sha, split_of
from .verify import AXIOMS, LEAN, LIBS

N = 96
BASE = ('rfl','simp','grind','aesop')
IDENT = r"[\w'₀-₉]+(?:\.[\w'₀-₉]+)*"
SAFE = re.compile(r'(?:rfl|trivial|assumption|simp_all|simp|grind|aesop|linarith|omega|decide|ring|norm_num|'
                  r'positivity|constructor|ext|tauto|fun_prop|infer_instance|contradiction|'
                  r'(?:exact|apply|refine|simpa using) '+IDENT+r'|'
                  r'(?:rw|rwa|simp|simp only) \[(?:← )?'+IDENT+r'(?:, (?:← )?'+IDENT+r')*\])')
BAD = re.compile(r'\b(?:sorry|sorryAx|admit|axiom|native_decide|run_tac|unsafe|by|do|where|decreasing_by)\b')


def source_prefix(lines, i, name):
    head, sep, tail = ''.join(lines[i:i+12]).partition(':=')
    if not sep or not re.match(r'\s*by\b',tail) or not re.fullmatch(IDENT,name):
        return None
    if not re.match(r'^(?:theorem|lemma) +'+re.escape(name)+r'(?=[\s:({\[])',head):
        return None
    if re.search(r'\b(by|let|if|match|where|show|do|have|obtain|suffices)\b|--|/-|=>',head):
        return None
    prefix = ''.join(lines[:i])+head+':= by\n  '
    return prefix


def panel(count=N):
    data = (SHARED/'mathlib_ds/dev_theorems.jsonl').read_bytes()
    if sha(data) != json.loads((ROOT/'data_summary.json').read_text())['dev_sha']:
        raise ValueError('dev drift')
    rows = sorted(map(json.loads,data.splitlines()),key=lambda x:sha(json.dumps(x,sort_keys=True).encode()))
    result = []
    for row in rows:
        rel = row['file']
        if split_of(rel) != 'dev' or not rel.startswith('Mathlib/') or '..' in rel:
            raise ValueError(rel)
        lines = (MATHLIB/rel).read_text().splitlines(keepends=True)
        i = row['decl_line']-1
        prefix = source_prefix(lines, i, row['decl'])
        if not prefix:
            continue
        result.append((row,prefix))
        if len(result)==count:
            return result
    raise ValueError('short panel')


def axiom_ok(log, name, returncode):
    if returncode or 'sorry' in log:
        return False
    name = name.removeprefix('_root_.')
    pattern = r"^'([^\n]+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]+)\])[ \t]*$"
    records = [m for m in re.finditer(pattern,log,re.M)
               if m[1]==name or m[1].endswith('.'+name)]
    if len(records)!=1:
        return False
    axioms = records[0][2]
    return not axioms or {a.strip() for a in axioms.split(',')} <= AXIOMS


def certify(prefix, name, tac):
    if not SAFE.fullmatch(tac) or BAD.search(tac) or name in tac.split():
        return dict(why='unsupported', seconds=0.)
    return _compile(prefix,name,tac)


def _compile(prefix,name,tac,*,address_gib=24):
    code = prefix+tac+'\n#print axioms '+name+'\n'
    begin = time.monotonic()
    with tempfile.NamedTemporaryFile('w',dir=ROOT,suffix='.lean') as f:
        f.write(code)
        f.flush()
        try:
            p = subprocess.run(['prlimit',f'--as={address_gib<<30}','--',LEAN,'-j1',f.name],
                               env=dict(os.environ,LEAN_PATH=LIBS),timeout=40,capture_output=True,text=True)
        except subprocess.TimeoutExpired:
            return dict(why='timeout',seconds=time.monotonic()-begin)
    log = p.stdout+p.stderr
    ok = axiom_ok(log, name, p.returncode)
    return dict(why='verified' if ok else 'lean_error' if p.returncode else 'uncertified',
                seconds=time.monotonic()-begin, tail=log[-550:])


def predict(rows, run):
    import torch
    from .model import Config, Decoder
    from .train import SEP, END
    z = torch.load(ROOT/run/'last.pt',weights_only=True,map_location='cpu')
    if z['stats']['step'] != z['spec']['steps']:
        raise ValueError('training incomplete')
    model = Decoder(Config(**z['spec']['config']))
    model.load_state_dict(z['model'])
    model.eval()
    outputs = []
    window = z['spec']['window']
    with torch.inference_mode():
        for row,_ in rows:
            if blocked():
                raise SystemExit('blocked')
            prompt = list(row['goal'].encode()[-window:])+[SEP]
            answer = []
            for _ in range(64):
                x = torch.tensor([prompt+answer])
                nxt = int(model(x,last=True).argmax(-1))
                if nxt>=256:
                    break
                answer.append(nxt)
            outputs.append(dict(tactic=bytes(answer).decode(errors='replace') if nxt==END else '',
                                tokens=len(answer)+int(nxt>=256)))
    return outputs


def main(run):
    start()
    out = ROOT/('dev-'+run+('-v2' if run=='controls' else ''))
    out.mkdir(exist_ok=True)
    t0 = time.monotonic()
    rows = panel()
    cache = out/'pred.json'
    if run=='controls':
        attempts = [[dict(tactic=t,tokens=0) for t in BASE] for _ in rows]
    else:
        if not cache.exists():
            begin = time.monotonic()
            candidates = predict(rows,run)
            atomic(cache,json.dumps(dict(rows=candidates,gen_s=time.monotonic()-begin)))
        attempts = [[x] for x in json.loads(cache.read_text())['rows']]

    def work(i):
        row,prefix = rows[i]
        path = out/f'{i}.json'
        if not path.exists():
            result = []
            for attempt in attempts[i]:
                if blocked():
                    return
                result.append(dict(attempt,**certify(prefix,row['decl'],attempt['tactic'])))
            atomic(path,json.dumps(dict(file=row['file'],line=row['decl_line'],
                                        sha256=sha(prefix.encode()),attempts=result)))
        return json.loads(path.read_text())

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(work,range(N)))
    if None in results:
        raise SystemExit('interrupted')
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    summary = dict(solved=[i for i,r in enumerate(results) if any(
        a['why']=='verified' for a in r['attempts'])], wall=time.monotonic()-t0,
        cpu=time.process_time()+used.ru_utime+used.ru_stime,
        verify_s=sum(a['seconds'] for r in results for a in r['attempts']))
    print(summary)
    atomic(out/'summary.json',json.dumps(summary))


if __name__ == '__main__':
    main(sys.argv[1])
