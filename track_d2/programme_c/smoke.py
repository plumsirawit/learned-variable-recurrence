"""Fixed shape calibration only. No real examples, output weights or generated text."""
import random
import time
from pathlib import Path

from ..corpus import sha
from ..cpu_budget import require
from ..f2_data import formal, goal
from .model import Policy, SCIENCE, SHAPES, depth, encode, tg, torch


def fixture():
    # Original formal fixtures. Four length strata. No historical vocabulary or trace input.
    examples = []
    for i in range(64):
        g = "".join(f"x{k} : Nat\n" for k in range((8, 16, 27, 47)[i % 4]))
        g += "⊢ (x0 + (x1 + x2)) = (x0 + (x1 + x2))"
        t = "skip; " * (i % 8) + "rfl"
        require(goal(g) and formal(t))
        examples.append((g, t))
    vocab = tg.build_vocab(examples, min_count=1)
    # Unused numerical slots model softmax cost only. No pre-existing character inventory.
    vocab.update({-i: i+3+len(vocab) for i in range(1,434-len(vocab))})
    require(len(vocab) == 433)
    return [encode(g, t, vocab) for g, t in examples], vocab


def clock():
    torch.cuda.synchronize()
    return time.monotonic()


def arm_profile(arm, ready):
    ready()
    torch.cuda.reset_peak_memory_stats()
    torch.manual_seed(101)
    rows, vocab = fixture()
    groups = sorted(rows, key=lambda row: len(row[0]))
    labels = sum(len(x)-p for x,p in rows)
    batch = [tg.batchify(groups[i:i+8], "cuda") for i in range(0,64,8)]
    padded = sum(ids.numel() for ids,_ in batch)
    start = clock()
    m = Policy(arm, vocab).cuda()
    opt = torch.optim.AdamW(m.parameters(), lr=3e-4/1000, betas=(.9,.95), weight_decay=.01)
    init = clock()-start
    rng = random.Random(1101)
    recurrent = arm.startswith("R-")
    samples = []
    for i in range(4):
        ready()
        r = (6 if i == 3 else depth(rng)) if recurrent else None
        m.r_now = r
        start = clock()
        opt.zero_grad(set_to_none=True)
        for ids, tgt in batch:
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logits = m(ids)
                loss = torch.nn.functional.cross_entropy(logits.flatten(0,1), tgt.flatten(), reduction="sum")
            (loss / labels).backward()
        norm = torch.nn.utils.clip_grad_norm_(m.parameters(), 1., error_if_nonfinite=True)
        opt.step()
        elapsed = clock()-start
        samples.append(dict(r=r, seconds=round(elapsed,6), grad_norm=round(norm.item(),4)))
    peak = torch.cuda.max_memory_allocated()
    m.eval()
    ready()
    # Fixed-prefix scoring. No decoding, search or recording token choices.
    pfx = batch[2][0][:,:128]
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        m(pfx)
        start = clock()
        for _ in range(20):
            m(pfx)
        elapsed = clock()-start
    return dict(params=sum(p.numel() for p in m.parameters()), init_s=round(init,5),
                samples=samples, peak_bytes=peak, prefix_rows_s=round(160/elapsed),
                supervised=labels, padded=padded, useful=sum(len(s) for s,_ in rows),
                positions_s=round(2*padded/sum(s["seconds"] for s in samples[1:3])))


def profile(ready):
    require(torch.cuda.device_count()==1 and torch.cuda.get_device_name(0)=="NVIDIA L40S")
    from . import model
    return dict(science=SCIENCE, engine=sha(Path(model.__file__)), calibration=sha(Path(__file__)),
                local_tacgen=sha(Path(tg.__file__)), torch=torch.__version__, device="NVIDIA L40S",
                dtype="bf16", compiled=False, source="original formal fixtures only", student_uses=[],
                arms={arm:arm_profile(arm, ready) for arm in SHAPES})
