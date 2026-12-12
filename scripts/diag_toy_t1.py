import sys, random, time, torch, torch.nn.functional as F
sys.path.insert(0, "/home/c/spongn/Documents/learned-variable-recurrence")
from lvr import data as D
from lvr.models import build
from lvr.configs import MODEL_CFGS
from lvr.training import per_example_ce, exact_match
torch.set_num_threads(8)
task, diffs = int(sys.argv[1]), [int(x) for x in sys.argv[2].split(",")]
r = random.Random(0)
def batch(n):
    ex = [D.GEN[task](r, r.choice(diffs)) for _ in range(n)]
    return torch.tensor([e.tokens for e in ex]), torch.tensor([e.label for e in ex])
xv, yv = batch(512)
for variant in ["baseline", "emb_scale"]:
    torch.manual_seed(0)
    m = build(MODEL_CFGS["U"])
    if variant == "emb_scale":
        orig = m.emb.forward
        scale = m.d ** 0.5
        m.emb.forward = lambda x, o=orig: o(x) * scale
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
    t0 = time.time(); out = []
    for step in range(1, int(sys.argv[3]) + 1):
        x, y = batch(64)
        loss = per_example_ce(m(x), y).mean()
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if step % 500 == 0:
            with torch.no_grad():
                acc = float(exact_match(m(xv), yv).float().mean())
            out.append((step, round(float(loss.detach()), 3), round(acc, 3)))
    print(task, diffs, variant, out, f"{time.time()-t0:.0f}s", flush=True)
