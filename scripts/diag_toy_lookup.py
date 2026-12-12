import sys, random, torch
sys.path.insert(0, "/home/c/spongn/Documents/learned-variable-recurrence")
from lvr import data as D
from lvr.models import build
from lvr.configs import MODEL_CFGS
from lvr.training import per_example_ce, exact_match
torch.set_num_threads(8); torch.manual_seed(0)
r = random.Random(0)
mode = sys.argv[1]
def batch(n):
    xs, ys = [], []
    for _ in range(n):
        e = D.gen_t1(r, 1)
        start = e.tokens[66] - D.NUM0
        succ0 = e.tokens[2] - D.NUM0             # successor of vertex 0 (fixed position 2)
        lab = {"copy_start": start, "succ_of_0": succ0, "succ_of_start": e.label[0]}[mode]
        xs.append(e.tokens); ys.append([lab] + [-100] * 7)
    return torch.tensor(xs), torch.tensor(ys)
m = build(dict(MODEL_CFGS["U"], pos=sys.argv[2]))
opt = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95))
xv, yv = batch(512)
for step in range(1, int(sys.argv[3]) + 1):
    x, y = batch(64)
    loss = per_example_ce(m(x), y).mean()
    opt.zero_grad(); loss.backward(); opt.step()
    if step % 2000 == 0:
        with torch.no_grad():
            print(mode, sys.argv[2], step, round(float(loss.detach()), 3), float(exact_match(m(xv), yv).float().mean()), flush=True)
