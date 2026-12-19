from pilot_feedback import capture_draws, feedback_prefix, fallback_plans

raw = [dict(tac="apply bad", logp=-1., status="emitted"),
       dict(tac="ex", logp=None, status="truncated"),
       dict(tac="apply h", logp=-2., status="emitted"),
       dict(tac="apply h", logp=-3., status="emitted"),
       dict(tac="", logp=None, status="empty")]
kw = dict(requested=5, generation_s=.3, retrieval_s=.02, seed=9)
b = capture_draws(raw, **kw)
s = b["candidates"]
assert len(b["raw"]) == 5 and [r["draw"] for r in s] == [0,2,3]
assert s[2]["duplicate_of"] == 1
assert fallback_plans(b, "h : True", [], 2, 0, 7)["lexical_logp"] == [8,9]
events = [dict(id=i, called=True, observed=True, verified=None, feedback=str(i)) for i in range(2)]
assert feedback_prefix(s,events,"memoryless") == []
assert feedback_prefix(s,events,"explicit")[0]["response"] == "0"
assert feedback_prefix(s,events,"shuffled",1)[0]["response"] == "1"
for action in (lambda: capture_draws(raw[:-1], **kw),
               lambda: feedback_prefix(s,[dict(events[0],verified=True)],"explicit"),
               lambda: feedback_prefix(s,[dict(events[0],called=False)],"explicit")):
    try:
        action()
    except ValueError:
        continue
    raise AssertionError("invalid feedback or incomplete generation accepted")
