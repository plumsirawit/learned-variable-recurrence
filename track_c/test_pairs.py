from pairs import *

y = np.zeros((20,8),bool)
y[:10,0] = True
y[:9,1] = True
y[10:,3] = True
cost = np.ones_like(y,dtype=int)
cost[:,0] *= 2
assert fixed(y,cost,2)==(3,0)
assert neighbours(y)==((0,3),(0,3))
assert replay(y,cost,cost,np.tile([3,0],(20,1))).sum(0).tolist()==[20,30,40,40]
scores = target(y.astype("f"),"J")
assert scores[0,8]==1 and scores[9,8]==1 and target(y.astype("f"),"I")[9,8]==.5
scores[0,8:] = 0
scores[0,9] = 2
scores[0,2] = 3
assert choose_pairs(scores)[0].tolist()==[2,0]
assert np.allclose(contrasts(["a","b"],np.ones((2,2))),100)
