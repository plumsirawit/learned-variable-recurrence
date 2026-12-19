import itertools
import json

from rewrite_report import features,edit,study


def slow(a,b):
    dp = list(range(len(a)+1))
    for j,x in enumerate(b,1):
        row = [j]
        for i,y in enumerate(a,1):
            row.append(min(dp[i]+1, row[-1]+1,dp[i-1]+int(x!=y)))
        dp = row
    return dp[-1]


words = [x for j in range(5) for x in itertools.product("ab",repeat=j)]
for a in words:
    for b in words:
        assert slow(a,b)==edit(a,b)

state = [["v5","v6"],["v6","v5"]]
assert features(state,"E")!=features(state,"M")
assert features(state,"S")[6]==1
rows = []
fail = ["error",2,3]
ok = ["ok",1,2]
for i in range(300):
    a = dict(a=["partial",1,1],s=state,y=[fail,ok,fail,fail])
    b = dict(a=["partial",1,1],s=None,y=[fail]*4)
    c = dict(a=fail,s=None,y=[])
    rows.append(dict(module=str(i),actions=[b,a,c,c]))
r = study(rows,1.)
assert r["mixed"]==r["test"]==r["oracle"]
assert r["arms"]["first"]["mean"][0]==0
assert r["arms"]["random"]["mean"][0]==r["test"]/2
assert r["arms"]["edit"]["mean"][:2]==[r["test"],r["test"]*6]
assert not r["passed"]
json.dumps(r)
