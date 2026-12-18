"""C07 paired inference and optional owner notification."""
from email.message import EmailMessage
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from track_c.memory import ARMS, CELLS, SEEDS, save


def aggregate(out):
    grid = {}
    digest = None
    for width in (32,128):
        for size in (2000,20000):
            cfg = f"{width}-{size}"
            data = [json.loads((out/str(seed)/f"{cfg}.json").read_text()) for seed in SEEDS]
            digest = digest or data[0]["digest"]
            assert all(r["digest"]==digest for r in data)
            grid[cfg] = {"resources":[{k:v for k,v in r.items() if k!="evals"} for r in data]}
            for n,d in CELLS:
                key = f"{n}-{d}"
                scores = {}
                for arm in ARMS:
                    a = np.array([r["evals"][key][arm] for r in data])
                    assert a.shape==(3,1000,4)
                    scores[arm] = dict(pct=round(a[:,:,0].mean()*100,3),
                       solved=a[:,:,0].sum(1).tolist(), rows=round(a[:,:,1].mean(),3),
                       ms=round(a[:,:,2].mean()/1e6,4),flops=round(a[:,:,3].mean(),2))
                grid[cfg][key] = scores
    # Last config is the frozen primary readout, n=15, d=20.
    arms = ARMS[1:-1]
    primary = grid["128-20000"]["15-20"]
    best = max(arms,key=lambda a:primary[a]["pct"])
    z = np.array([[[v[0] for v in r["evals"]["15-20"][a]] for a in ARMS] for r in data])
    assert (z[:,-1:,:] >= z[:,:-1,:]).all()
    diff = (z[:,0:1,:]-z[:,1:-1,:]).mean(0).T*100
    rng = np.random.default_rng(20261222)
    boot = [diff[rng.integers(1000,size=(100,1000))].mean(1) for _ in range(100)]
    limits = np.quantile(np.concatenate(boot),[.025/len(arms),1-.025/len(arms)],axis=0)
    contrasts = {a:[round(diff[:,i].mean(),4), *limits[:,i].round(4).tolist()] for i,a in enumerate(arms)}
    passed = (contrasts[best][0]>=3 and limits[0].min()>0 and
              all(x>y for x,y in zip(primary["M"]["solved"],primary[best]["solved"])) and
              primary["M"]["flops"]<=1.1*primary["root"]["flops"])
    return dict(grid=grid,primary_contrasts=contrasts,best=best,passed=bool(passed))


def body(report):
    primary = report["grid"]["128-20000"]["15-20"]
    desc = {"root":"reverse with meeting table", "reverse":"plain reverse",
            "fraction":"fixed fraction", "random":"random checkpoint",
            "weakest":"before the weakest move", "G":"goal-only",
            "U":"unrelated trajectory"}
    k = report["best"]
    diff,lo,hi = report["primary_contrasts"][k]
    verdict = "met" if report["passed"] else "did not meet"
    return f"""The learned checkpoint reader {verdict} the predeclared promotion criteria.

On 1,000 fresh length-15, distance-20 braid problems across three seeds, it solved {primary['M']['pct']:.2f}% optimally. The strongest control ({desc[k]}) solved {primary[k]['pct']:.2f}%. The difference was {diff:+.2f} points (simultaneous paired interval {lo:+.2f} to {hi:+.2f}).

The exact meeting table alone reached {primary['root']['pct']:.2f}%. With hindsight, the best checkpoint per problem reached {primary['oracle']['pct']:.2f}%. That last number is a diagnostic ceiling.

This run used synthetic rewrite checks. It does not establish a benefit on mathematical library proofs. The aggregate is in the Euler job directory.

Codex"""


if __name__=="__main__":
    folder = Path(sys.argv[1])
    report = aggregate(folder)
    save(folder/"summary.json",report)
    if os.getenv("TRACK_C_RECIPIENT"):
        msg = EmailMessage()
        msg["To"] = os.environ["TRACK_C_RECIPIENT"]
        msg["Subject"] = "[LVR-Euler-Codex] Failed-path memory results"
        msg.set_content(body(report))
        try:
            subprocess.run(["/usr/sbin/sendmail","-i","-t"],input=msg.as_bytes(),check=True,timeout=60)
            print("Host mail accepted")
        except (OSError,subprocess.SubprocessError):
            print("Mail failed, send milestone via Gmail")
