"""C08. Conditional proof coverage and full-policy cost on internal train-file splits."""
from collections import Counter
from email.message import EmailMessage
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

from analyze import SEEDS, heldout
from prefix import sha, training
from route import evaluate


def load(folder):
    manifest = (folder/"manifest.json").read_text()
    jobs = json.loads(manifest)[4:]
    assert len(jobs) and len({j[0] for j in jobs})==len(jobs)
    status,targets = Counter(),Counter()
    seconds = 0.
    unique = {}
    for rel,n,h in sorted(jobs):
        data = json.loads((folder/(sha(rel)+".json")).read_text())
        assert training(rel) and (rel,n,h)==(data["file"],data["planned"],data["source"])
        s = data["status"]
        status[s] += 1
        targets[s] += n
        seconds += data["seconds"]
        assert len(data["rows"])==(n if s=="ok" else 0)
        for r in sorted(data["rows"],key=lambda r:r["line"]):
            r["module"]=rel
            unique.setdefault(r["type"],r)
    rows = list(unique.values())
    test = [r for r in rows if heldout(r["module"])]
    results = dict(manifest=sha(manifest),files=status,planned=targets,unique=len(rows),
                   test_modules=len({r["module"] for r in test}),seconds=seconds,
                   complete=status["ok"]/len(jobs),test=len(test))
    if test:
        results["actions"] = [Counter(r["actions"][a][0] for r in test) for a in range(len(test[0]["actions"]))]
    return results,rows


def assess(res,complete):
    if "blocked" in res:
        return
    always = res["arms"]["always"]
    count = res["arms"]["count"]
    size = [res["arms"][f"size-{s}"] for s in SEEDS]
    means = list(map(statistics.mean,zip(*size)))
    recall = [s[1]/always[1] for s in size]
    saving,lo,_ = res["size_vs_always"]
    infer = statistics.mean(res["costs"][f"size-{s}"]["all_infer_s"] for s in SEEDS)
    seconds = (always[4]-means[4])/1000 - infer - res["feature_s"]
    underpowered = res["underpowered"] or complete<.75
    meets = saving>=10 and lo>0 and statistics.mean(recall)>=.95 and min(recall)>=.90 and seconds>0
    dominated = count[1]>=means[1] and count[3]<=means[3]
    decision = ("underpowered" if underpowered else "failed" if not meets else
                "count_dominates" if dominated else "size_passed")
    res["verdict"] = dict(decision=decision,mean_size=means,recall=recall,
                          count_dominates=dominated,net_seconds=seconds)


def study(folder):
    summary,rows = load(folder)
    if not rows or not summary["test"]:
        summary["blocked"]="No usable evaluation rows"
        return summary
    for name,idx in (("full",8),("only",4)):
        data = []
        for r in rows:
            a = r["actions"]
            menu = a[:7]
            menu[4] = a[idx]
            data.append(dict(module=r["module"],x=r["x"],r=menu,p=a[7]))
        try:
            res = evaluate(data,size_study=True)
        except ValueError as e:
            if str(e)!="Empty partition":
                raise
            res = dict(blocked=str(e))
        assess(res,summary["complete"])
        summary[name] = res
    return summary


def message(report):
    msg = EmailMessage()
    msg["To"] = os.environ["TRACK_C_RECIPIENT"]
    msg["Subject"] = "[LVR-Euler-Codex] Mathlib prefix study"
    body = [f'The Euler run completed {report["files"].get("ok",0)} of '
            f'{sum(report["files"].values())} planned files. It retained {report["unique"]} unique '
            f'goals and {report["test"]} internal holdout goals within the project training split.']
    for key in ("full","only"):
        label = "Full grind" if key=="full" else "Restricted grind"
        if key not in report or "verdict" not in report[key]:
            body.append(f"{label} had insufficient data.")
            continue
        v = report[key]["verdict"]
        point,lo,hi = report[key]["size_vs_always"]
        verdict = {"size_passed":"met the gate","count_dominates":"was matched or beaten by counting",
                   "failed":"missed the gate","underpowered":"was underpowered"}[v["decision"]]
        body.append(f"{label} as the final tactic with size-based routing {verdict}. The estimated "
                    f"work saving was {point:.2f}% (paired interval {lo:.2f} to {hi:.2f}%). "
                    f"Mean recall of exclusive proofs was {100*statistics.mean(v['recall']):.2f}%.")
    body.append("This is offline replay of automation-enabled kernel checks in instrumented source files. "
                "Online wall-time savings remain untested.")
    msg.set_content("\n\n".join(body+["Codex"]))
    return msg


if __name__=="__main__":
    out = Path(sys.argv[1])
    report = study(out)
    dest = out/"summary.json"
    dest.with_suffix(".tmp").write_text(json.dumps(report,indent=2)+"\n")
    dest.with_suffix(".tmp").replace(dest)
    print(report["files"],report["test"])
    if os.getenv("TRACK_C_RECIPIENT"):
        try:
            subprocess.run(["/usr/sbin/sendmail","-i","-t"],input=message(report).as_bytes(),
                           check=True,timeout=60)
            print("Host mail accepted")
        except (OSError,subprocess.SubprocessError):
            print("Mail failed, send milestone via Gmail")
