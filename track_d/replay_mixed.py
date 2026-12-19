"""D0-E1b. Offline replay of the original samples using reviewed proof syntax."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import re
import resource
import textwrap
import time

from .control import ROOT, start, blocked, atomic
from .data import sha
from .fetch import REVS
from .mixed import manifest
from .verify import check

WORDS = set("""
.dvd_of_dvd_pow .mp Complex.I_im Complex.I_re Complex.add_im Complex.add_re Complex.ext_iff
Complex.mul_im Complex.mul_re Fact Finset.Icc Finset.sum_Icc_succ Finset.sum_Icc_succ_top
Int.add_emod Int.dvd_of_emod_eq_zero Int.emod_eq_zero_of_dvd Int.floor Int.floor_eq_iff
Int.mul_emod Int.ofNat_dvd_right.mp Int.pow_succ Nat.Prime.dvd_of_dvd_pow Nat.dvd_of_mod_eq_zero
Nat.factorial Nat.lcm Nat.mul_add Nat.odd_iff.mpr Nat.pow_succ Nat.prime_iff.mp Odd
Prime.dvd_of_dvd_pow Prime.dvd_of_dvd_pow_left Real.sqrt Real.sqrt_eq_iff_sq_eq
_ a all_goals apply assumption at b by by_contra calc cases cases' constructor contradiction
eq1 eq2 eq3 eq4 exact exact_mod_cast exfalso f field_simp h ha1 ha2 ha3 have hb hb0 hb1 hb2 hb3
heq hn ht ht_eq ht_pos ih in induction interval_cases intro k linarith m mul_eq_zero.mp mul_left_inj'
n nlinarith norm_num omega p p.Prime pow_succ pow_two pow_zero push_neg q r rcases rfl ring ring_nf
rows rw seats show simp simpa specialize succ t this try using with x zero ℕ ℝ ℤ
""".split())
PUNCT = set('!%()*+,-/:;<=>[]^{|}·↑→∀∑∣∧≠≤≥⊢⟨⟩')


def body(text,src,additional=frozenset(),punctuation=frozenset()):
    blocks = re.findall(r'```lean4?\s*\n(.*?)```',text,re.S)
    if not blocks:
        return 'no_code',None
    code = re.sub(r'--[^\n]*','',blocks[-1])
    if '/-' in code or len(re.findall(r'\btheorem\b',code))!=1:
        return 'unsupported_structure',None
    m = re.search(r'^\s*(theorem\s+.*?:=\s*by)\b(.*)\Z',code,re.M|re.S)
    stmt = src[src.index('theorem '):].removesuffix('sorry').strip()
    if not m or m[1].split()!=stmt.split():
        return 'statement_changed',None
    proof = textwrap.dedent(m[2]).strip()
    if re.search(r'\b(sorry|admit|native_decide|axiom|sorryAx)\b',proof):
        return 'forbidden',None
    words = re.findall(r"[\w'.]+",proof)
    if (not words or len(proof)>10000 or set(re.findall(r"[^\w\s'.]",proof))-PUNCT-punctuation or
            any(w not in WORDS and w not in additional and not re.fullmatch(r'[0-9]+|h[0-9₀-₉]+(?:\.(?:[12]|left|right))*',w)
                for w in words)):
        return 'unsupported',None
    return 'candidate',proof.replace('\n','\n  ')


def main(kind, scenario="mixed"):
    from .mixed import SCENARIOS
    cap, seed, _ = SCENARIOS[scenario]
    start()
    begin = time.monotonic()
    output = ROOT/('replay-'+scenario)/kind
    output.mkdir(exist_ok=True,parents=True)
    files = manifest()
    work = []
    for offset in range(0,len(files),4):
        info = json.loads((ROOT/scenario/f'{kind}-{offset}.json').read_text())
        if info.get('cap',4096)!=cap or info.get('seed',17+offset)!=seed+offset:
            raise ValueError('scenario mismatch')
        if info['revision']!=REVS[kind] or info['interrupted'] or len(info['rows'])!=16:
            raise ValueError('invalid batch')
        for i,r in enumerate(info['rows']):
            f=files[offset+i//4]
            if (r['name'],r['sha256'],r['k'])!=(f.stem,sha(f.read_bytes()),1+i%4):
                raise ValueError('source mismatch')
            work.append((f,r))

    def verify(job):
        p,row = job
        path = output/f"{p.stem}-{row['k']}.json"
        if blocked():
            raise SystemExit('paused')
        key = sha(json.dumps(row).encode())
        if not path.exists():
            src = p.read_text().strip()
            why, proof = body(row['text'],src)
            first = check(src,p.stem,proof) if proof else dict(why=why,seconds=0.)
            again = None
            if first['why']=='verified':
                again = check(src,p.stem,proof)
            result = dict(key=key,first=first,replay=again,name=p.stem,k=row['k'],tokens=row['tokens'],
                          why='replay_failed' if again and again['why']!='verified' else first['why'])
            atomic(path,json.dumps(result))
        result = json.loads(path.read_text())
        if result['key']!=key:
            raise ValueError('proposal mismatch')
        return result

    with ThreadPoolExecutor(max_workers=3) as executor:
        results = list(executor.map(verify,work))
    cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
    summary = dict(status=Counter(r['why'] for r in results),verified={k:sorted(
        {r['name'] for r in results if r['why']=='verified' and r['k']<=k}) for k in (1,4)},
        check_s=sum(r['first']['seconds'] for r in results),
        replay_s=sum(r['replay']['seconds'] for r in results if r['replay']),
        cpu_s=time.process_time()+cpu.ru_utime+cpu.ru_stime,wall_s=time.monotonic()-begin)
    atomic(output/'summary.json',json.dumps(summary,indent=2))
    print(summary)


if __name__=='__main__':
    import sys
    main(*sys.argv[1:])
