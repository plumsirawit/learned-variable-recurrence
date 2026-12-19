from dispatch import valid,schedule,proof,TACTICS,ORDERS

assert len(set(ORDERS))==6
assert [schedule(n) for n in (0,10,11,40,41)]==[[3,6],[3,6],[6],[6],[0]]
text = "module\n\ntheorem goal : True := by trivial\ntheorem other : True := by trivial\n"
for i,tac in enumerate(TACTICS):
    assert proof(text,3,i)=="module\n\ntheorem goal : True := by "+tac+"\n"
assert valid([dict(arm="route",count=[10,[0,0]],line=3,name="goal",ids=[3,6],
                   actions=[["ok",1,3]])],{3:"goal"},"route")
