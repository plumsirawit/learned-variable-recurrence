"""D0-E3. Whole-validation audit, conservative proof compiler and fixed controls."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import resource
import subprocess
import tempfile
import time

from .control import ROOT, start, blocked, atomic
from .data import sha
from .kimina import VALID, messages
from .verify import LEAN, LIBS, check
from . import replay_mixed
from .sensitivity import EXTRA

FIXED = ('norm_num','decide','linarith','omega','ring','aesop','grind','nlinarith')
COMMON = """by_cases by_contradiction clear convert congr congrArg dec_trivial decide dsimp
ext field_simp fin_cases funext gcongr grind injection left linarith mul_nonneg nlinarith
norm_cast norm_num omega only obtain positivity push_cast refine right ring ring_nf simp_all
simp_rw sub_nonneg sub_pos suffices symm tauto trivial use zify positivity aesop unfold
add_comm add_assoc mul_assoc mul_comm mul_left_comm mul_right_comm add_mul add_zero zero_add
zero_mul mul_zero mul_one one_mul one_pow sq_nonneg add_nonneg div_nonneg ne_of_gt
le_of_lt pow_nonneg abs_nonneg Nat.succ Nat.succ_eq_add_one Nat.add_comm Real.sqrt_sq_eq_abs
Real.sq_sqrt Real.sqrt_nonneg Real.sqrt_mul Real.sqrt_sq Real.abs_eq_self Real.sqrt_pos_of_pos
Nat.ModEq Int.ModEq Nat.dvd_iff_mod_eq_zero Int.natAbs Nat.coprime_iff_gcd_eq_one
Nat.gcd Nat.Prime Nat.succ_ne_zero Nat.zero_lt_succ Nat.cast_ofNat Nat.cast_add Finset.range
Finset.sum_range_succ Finset.sum_const Finset.card_range abs abs_of_pos abs_of_neg abs_of_nonneg
dvd_refl dvd_trans pow_add pow_mul div_eq_mul_inv eq_div_iff div_eq_iff mul_eq_zero
le_refl lt_irrefl False.elim False True And Or Not Iff Even ℂ ℝ ℕ ℤ ℚ from at as change
let replace generalize subst rename_i with in repeat first done skip on_goal local_hypothesis
"""

def files():
    paths = sorted(VALID.glob('*.lean'),key=lambda p:sha(('D0-E3/'+p.name).encode()))
    if len(paths)!=244:
        raise ValueError('validation set drift')
    for p in paths:
        text = p.read_text()
        if not re.fullmatch(r'\w+',p.stem) or 'theorem '+p.stem not in text or text.count('sorry')!=1:
            raise ValueError(p.name)
        messages('RL',text)
    return paths


def candidate(text,src):
    allowed = set(EXTRA.split()+COMMON.split())
    variables = re.findall(r"[\w'.]+",src[src.index('theorem '):])
    allowed.update(w for w in variables if w not in ('theorem','sorry'))
    for token in re.findall(r"[\w'.]+",text):
        if re.fullmatch(r"(?:[a-z]|h[a-z]?|eq|ha|hb|hc)[0-9₀-₉]*'*(?:\.[12])?",token):
            allowed.add(token)
    return replay_mixed.body(text,src,additional=allowed,punctuation=set('≡∃↔∨¬∈∉∩∪⊆≃∏ℤ⌈⌉⌊⌋∘±•∅'))


def version(p):
    begin = time.monotonic()
    with tempfile.NamedTemporaryFile('wb',dir=ROOT,suffix='.lean') as f:
        f.write(p.read_bytes())
        f.flush()
        try:
            r = subprocess.run(['prlimit','--as=34359738368','--',LEAN,'-j1',f.name],
                               env=dict(os.environ,LEAN_PATH=LIBS),text=True,capture_output=True,timeout=45)
            log = r.stdout+r.stderr
            why = 'elaborates' if not r.returncode and 'sorry' in log else 'incompatible'
        except subprocess.TimeoutExpired:
            log,why = '', 'timeout'
    return dict(why=why,seconds=time.monotonic()-begin,log=log[:600])


def run(kind):
    start()
    t0 = time.monotonic()
    paths = files()
    out = ROOT/'valid-checks'/kind
    out.mkdir(exist_ok=True,parents=True)
    tasks = []
    if kind=='symbolic':
        tasks = [(p,a,None) for p in paths for a in ('version',*FIXED)]
    elif kind in ('RL','Distill'):
        for i in range(0,len(paths),16):
            data = json.loads((ROOT/'valid'/f'{kind}-{i}.json').read_text())
            if data['interrupted'] or data['seed']!=20261219+i or data['cap']!=4096:
                raise ValueError('batch mismatch')
            for p,row in zip(paths[i:i+16],data['rows'],strict=True):
                if p.stem!=row['name'] or sha(p.read_bytes())!=row['sha256'] or row['k']!=1:
                    raise ValueError('record mismatch')
                tasks.append((p,kind,row))
    else:
        raise ValueError(kind)

    def verify(task):
        if blocked():
            return
        p,tac,row = task
        key = sha(p.read_bytes()+json.dumps([tac,row]).encode())
        dest = out/f'{p.stem}-{tac}.json'
        if not dest.exists():
            src = p.read_text().strip()
            again = None
            if tac=='version':
                initial = version(p)
            else:
                why,proof = ('candidate',tac) if row is None else candidate(row['text'],src)
                initial = check(src,p.stem,proof) if proof else dict(why=why,seconds=0.)
                if initial['why']=='verified':
                    again = check(src,p.stem,proof)
            status = 'replay_failed' if again and again['why']!='verified' else initial['why']
            atomic(dest,json.dumps(dict(key=key,why=status,name=p.stem,action=tac,initial=initial,again=again)))
        record = json.loads(dest.read_text())
        if record['key']!=key:
            raise ValueError('input changed')
        return record

    with ThreadPoolExecutor(max_workers=3) as executor:
        results=list(executor.map(verify,tasks))
    if None in results:
        raise SystemExit('interrupted')
    used=resource.getrusage(resource.RUSAGE_CHILDREN)
    summary=dict(n=len(results),wall_s=time.monotonic()-t0,cpu_s=time.process_time()+used.ru_utime+used.ru_stime,
                 check_s=sum(r['initial']['seconds'] for r in results),
                 replay_s=sum(r['again']['seconds'] for r in results if r['again']))
    atomic(out/'summary.json',json.dumps(summary))
    print(summary)


if __name__=='__main__':
    import sys
    run(sys.argv[1])
