"""Planning only. Calculate resource sensitivities without constructing a model."""
import json
import math
from statistics import NormalDist
from .model import Config,parameter_count

MODEL=Config(vocab=543,width=2048,heads=16,depth=20,hidden=5376,context=2048)
N=parameter_count(MODEL)
# One run, one training recipe, one accepted student. All training units are
# model positions processed, including padding, not unique text or loss tokens.
STAGES=dict(pretrain=20_000_000_000,human=500_000_000,teacher=250_000_000,ei=250_000_000)
# Sensitivity scenarios, not measured speeds for a 1B model.
CASES={'faster':(55,2500,1,2),'middle':(35,1200,2,3.2),'slower':(18,500,4,6)}


def power(discordance,delta,one_sided=False):
    z=NormalDist().inv_cdf
    return math.ceil((z(.95 if one_sided else .975)+z(.8))**2*discordance/delta**2)


def scenario(tf,decode,teacher_factor,seconds):
    train={k:6*N*n/(tf*1e12)/3600 for k,n in STAGES.items()}
    # Eight proposals per training root. Model-independent CPU cap includes
    # confirmation and initial attempts, with a 25% extra-call allowance.
    teacher=800000*.2289/8192*teacher_factor
    ei=800000*64/decode/3600
    # Two systems, one development and one future independent campaign.
    # 2048 roots apiece, 2048 sampled tokens and 30 total Lean calls per system.
    slots=2*2*2048
    evaluation=slots*2048/decode/3600
    tuning=sum(train.values())*.10
    recovery=(sum(train.values())+teacher+ei+evaluation+tuning)*.15
    gpu=dict(**train,teacher_draws=teacher,student_draws=ei,evaluation=evaluation,
             calibration_and_rehearsals=tuning,recovery=recovery)
    cpu=dict(teacher=1000000*seconds/3600,ei=1000000*seconds/3600,
             evaluation=slots*30*seconds/3600)
    return dict(gpu_h=gpu,exclusive=sum(gpu.values()),cpu_h=cpu,
                sequential_days=sum(gpu.values())/24,
                padded_per_s=tf*1e12/(6*N),cost_extra_billion=6*N*1e9/(tf*1e12)/3600)


def supply():
    # Full substitution in 512-position rows, capped at four exposures each.
    needed=math.ceil(STAGES['teacher']/(4*512))
    rates={}
    for k,hits in [('confirmed',562),('new_after_controls',13)]:
        attempts=math.ceil(needed*8192/hits)
        rates[k]=dict(expected_hits=800000*hits/8192,attempts=attempts,
                      mid_gpu_h=attempts*.2289/8192*2)
    return dict(target_distinct_rows=needed,rates=rates,
                extra_positions={passes:STAGES['pretrain']//passes-210850304
                                 for passes in (2,4)})


def main():
    print(json.dumps(dict(parameters=N,train_state_gib=16*N/2**30,resume_gib=12*N/2**30,
        snapshots_gib=28*N/2**30,supply=supply(),positions=STAGES,train_flop=6*N*sum(STAGES.values()),
        cases={k:scenario(*v) for k,v in CASES.items()},
        planning_power={str(p):[power(p,d) for d in (.01,.02,.03)]+[power(p,.05,True)]
                        for p in (.03,.10,.20)}),indent=2))


if __name__=='__main__':
    main()
