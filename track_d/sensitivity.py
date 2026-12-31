"""D0-E2 post hoc sensitivity only. Do not overwrite the frozen replay."""
import json
import resource
import time

from . import replay_mixed as replay
from .control import ROOT, atomic, start, blocked
from .mixed import manifest
from .verify import check

EXTRA = """z y eq5 pq eq6 hx hy hz sq_nonneg mul_pos ZMOD expand_mul eq7 Int.sub_emod hz' hx' hy' ℚ
Prime use Nat.odd_iff Int.ModEq.of_dvd Int.ModEq.trans Int.ModEq.symm Int.ModEq Dvd.dvd.sub
Nat.mul_sub_left_distrib Nat.pow_add Nat.mul_mod c h7b h7c hc1 hc2 eq_of_sub_eq_zero Nat.ModEq
h7a h7d sub_self h2' Nat.add_mod Int.floor_eq_iff.mpr mul_add sub_eq_add_neg"""


def main():
    start()
    begin = time.monotonic()
    files = manifest()
    replay.WORDS.update(EXTRA.split())
    replay.PUNCT.add('≡')
    results = []
    for scenario in ('extra','long'):
        for path in sorted((ROOT/scenario).glob('*.json')):
            model = path.name.split('-')[0]
            for row in json.loads(path.read_text())['rows']:
                dest = ROOT/f'replay-{scenario}'/model/f"{row['name']}-{row['k']}.json"
                rec = json.loads(dest.read_text())
                if rec['why']!='unsupported':
                    continue
                if blocked():
                    return
                p = next(p for p in files if p.stem==row['name'])
                src = p.read_text().strip()
                if replay.sha(p.read_bytes()) != row['sha256']:
                    raise ValueError('source changed')
                why,proof = replay.body(row['text'],src)
                if not proof:
                    raise ValueError(why)
                first = check(src,p.stem,proof)
                second = check(src,p.stem,proof) if first['why']=='verified' else None
                results.append(dict(model=model,scenario=scenario,name=p.stem,k=row['k'],first=first,second=second))
                print(scenario,model,p.stem,first['why'],second and second['why'])
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    summary = dict(cpu_s=time.process_time()+used.ru_utime+used.ru_stime,wall_s=time.monotonic()-begin)
    atomic(ROOT/'sensitivity.json',json.dumps(dict(summary,rows=results)))
    print(summary)


if __name__=='__main__':
    main()
