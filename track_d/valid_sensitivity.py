"""Post hoc second review of E3 unknown vocabulary only. Never replace frozen scores."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import resource
import time

from .control import ROOT, atomic, blocked, start
from .metrics import paired
from .valid import candidate, files, FIXED
from .valid_report import attempts, collect
from .verify import check
from . import replay_mixed

REVIEWED=""" . .mpr 1.2 3.562 4.641 Complex.I_mul_I Complex.ofReal_im Complex.ofReal_re
Finset.prod_Icc_succ_top Finset.prod_congr Finset.sum_congr Int.ceil_eq_iff Nat.add_mul
Nat.mod_eq_zero_of_dvd Nat.mul_assoc Nat.mul_comm Nat.one_le_pow Nat.pow_le_pow_of_le_right
Nat.pow_mod Nat.pow_mul Nat.pow_zero Nat.prime_iff_natAbs_prime.mpr Nat.strongRecOn Real.le_sqrt
Real.log Real.log_mul Real.log_pos Real.log_pow Real.logb Real.logb_rpow Real.lt_sqrt Real.pi_pos
Real.rpow_add Real.rpow_mul Real.sin_pos_of_pos_of_lt_pi Real.sin_sq_add_cos_sq Real.sqrt_eq_cases.2
Real.sqrt_le_left Real.sqrt_lt Real.sqrt_pos.mpr abs_lt.mp apply_fun fun h4.dvd_of_dvd_pow h_eq
h_eq10 h_eq11 h_eq3 h_eq4 h_eq5 h_eq6 h_eq7 h_eq8 h_eq9 hfa hfb hfx h₀.left h₀.right induction'
inl inr le_div_iff₀ mul_eq_zero.1 mul_ne_zero pow_ne_zero refine' sq_pos_of_ne_zero zpow_neg
zpow_ofNat σ.left_inv Complex.sub_im Complex.sub_re Finset.sum_lt_sum Int Nat.add_assoc
Real.cos_pos_of_mem_Ioo Real.cos_sq Real.logb_eq_iff_rpow_eq Real.logb_pow Real.pi_lt_31416
Real.pi_nonneg Real.sin_pos_of_pos Real.sin_sq Real.tan_eq_sin_div_cos ha_eq ha_pos hb_eq hσ1 hσ2
σ.right_inv"""


def run():
    start()
    t=time.monotonic()
    models=['Distill','RL']
    frozen=collect(models)
    paths=files()
    todo=[]
    solved={}
    targets={}
    controls=set()
    for arm in ['symbolic',*models]:
        dest=ROOT/'valid-checks'/arm
        solved[arm]=set()
        if arm in models:
            targets[arm]=attempts(paths,arm)[0]
        for p in paths:
            for a in FIXED if arm=='symbolic' else [arm]:
                rec=json.loads((dest/f'{p.stem}-{a}.json').read_text())
                if rec['why']=='verified':
                    solved[arm].add(p.stem)
                elif rec['why']=='unsupported':
                    todo.append((arm,p))
    controls=solved['symbolic']
    if len(todo)!=65:
        raise ValueError('unexpected candidate count')
    replay_mixed.WORDS.update(REVIEWED.split())
    replay_mixed.PUNCT.update('←⁻')
    folder=ROOT/'valid-secondary'
    folder.mkdir(exist_ok=True)

    def work(task):
        arm,p=task
        if blocked():
            return
        proof=targets[arm][p.stem]
        src=p.read_text().strip()
        why,tac=candidate(proof['text'],src)
        path=folder/f'{p.stem}-{arm}.json'
        if not path.exists():
            first=check(src,p.stem,tac) if tac else dict(why=why,seconds=0.)
            again=check(src,p.stem,tac) if first['why']=='verified' else None
            status='replay_failed' if again and again['why']!='verified' else first['why']
            atomic(path,json.dumps(dict(arm=arm,name=p.stem,why=status,first=first,again=again,
                                        frozen=frozen['replay_sha256'])))
        rec=json.loads(path.read_text())
        if rec['frozen']!=frozen['replay_sha256']:
            raise ValueError('primary replay drift')
        return rec

    with ThreadPoolExecutor(max_workers=3) as pool:
        records=list(pool.map(work,todo))
    if None in records:
        raise SystemExit('paused')
    report={}
    for arm in models:
        data=[r for r in records if r['arm']==arm]
        solved[arm].update(r['name'] for r in data if r['why']=='verified')
        report[arm]=dict(rechecked=Counter(r['why'] for r in data),total=len(solved[arm]),
                         vs_controls=paired(solved[arm],controls))
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    report.update(rl_vs_distill=paired(solved['RL'],solved['Distill']),
                  union=len(set.union(*solved.values())),wall_s=time.monotonic()-t,
                  cpu_s=time.process_time()+child.ru_utime+child.ru_stime,
                  frozen=frozen['replay_sha256'])
    atomic(folder/'summary.json',json.dumps(report,indent=2))
    print(report)


if __name__=='__main__':
    run()
