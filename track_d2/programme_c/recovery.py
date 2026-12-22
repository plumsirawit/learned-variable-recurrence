"""In-process interruption calibration using an anonymous private scratch file."""
import hashlib
import os
from pathlib import Path
import random
import tempfile

from .limits import WORK
from .model import Policy, SHAPES, depth, encode, order, tg, torch
from .smoke import clock, fixture
from ..corpus import sha
from ..cpu_budget import require
from ..f2_data import formal, goal


def maximum(vocab):
    # Pad only with legal Lean whitespace, keeping a well-formed reflexive goal.
    g = "".join(f"x{i} : Nat\n" for i in range(98))
    tail = "⊢ " + "(" * 25 + "x0" + ")" * 25 + " = x0"
    g = g + " " * (1200-len(g+tail)) + tail
    t = "skip; " * 31 + "   rfl"
    require(len(t) == 192 and len(g) == 1200 and goal(g) and formal(t))
    return tg.batchify([encode(g,t,vocab)]*8, "cuda")


def optimizer(model):
    return torch.optim.AdamW(model.parameters(), lr=3e-7, betas=(.9,.95), weight_decay=.01)


def update(m, opt, batch, r):
    m.r_now = r
    opt.zero_grad(set_to_none=True)
    with torch.autocast("cuda", dtype=torch.bfloat16):
        x, labels = batch
        loss = torch.nn.functional.cross_entropy(m(x).flatten(0,1), labels.flatten())
    loss.backward()
    norm = torch.nn.utils.clip_grad_norm_(m.parameters(), 1., error_if_nonfinite=True)
    opt.step()
    return loss.item(), norm.item()


def compare(arm, ready):
    ready()
    print("testing",arm,flush=True)
    torch.manual_seed(101)
    rows,vocab = fixture()
    # All digits needed for the long stress example. Replace unused numerical slots only.
    for c in "0123456789":
        if c not in vocab:
            vocab[c] = vocab.pop(next(k for k in vocab if type(k) is int))
    model = Policy(arm,vocab).cuda()
    opt = optimizer(model)
    rng = random.Random(1101)
    long_batch = maximum(vocab)
    require(not (long_batch[0] == tg.UNK).any())
    torch.cuda.reset_peak_memory_stats()
    start = clock()
    update(model, opt, long_batch, 6)
    stress_s = clock()-start
    peak = torch.cuda.max_memory_allocated()
    ready()
    with tempfile.TemporaryFile(dir=WORK) as stream:
        start = clock()
        torch.save(dict(arm=arm, weights=model.state_dict(), optimizer=opt.state_dict(),
                        depth_rng=rng.getstate(), cpu=torch.get_rng_state(), cuda=torch.cuda.get_rng_state(),
                        seed=101, cursor=8, epoch=0, vocab=vocab),stream)
        stream.flush()
        os.fsync(stream.fileno())
        size = stream.tell()
        write_s = clock()-start

        def next_step(m, o, depth_rng, seed, epoch, cursor):
            indices = order(len(rows), seed, epoch)[cursor:cursor+8]
            batch = tg.batchify([rows[i] for i in indices], "cuda")
            r = depth(depth_rng) if arm.startswith("R-") else 3
            return indices, r, update(m,o,batch,r)

        expected = next_step(model,opt,rng,101,0,8)
        ready()
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        stream.seek(0)
        start = clock()
        state = torch.load(stream,map_location="cpu",weights_only=True)
        require(state["arm"]==arm and state["vocab"]==vocab)
        clone = Policy(arm,state["vocab"]).cuda()
        clone.load_state_dict(state["weights"],strict=True)
        restored = optimizer(clone)
        restored.load_state_dict(state["optimizer"])
        rng2 = random.Random()
        rng2.setstate(state["depth_rng"])
        torch.set_rng_state(state["cpu"])
        torch.cuda.set_rng_state(state["cuda"])
        load_s = clock()-start
        actual = next_step(clone,restored,rng2,state["seed"],state["epoch"],state["cursor"])
        if expected!=actual or rng.getstate()!=rng2.getstate():
            raise ValueError(f"{arm} restore mismatch in cursor, depth, loss or gradient norm {expected[1:]} {actual[1:]}")
        for p,q in zip(model.parameters(),clone.parameters(),strict=True):
            require(torch.equal(p,q))
            require(opt.state[p].keys()==restored.state[q].keys())
            for key,t in opt.state[p].items():
                require(torch.equal(t,restored.state[q][key]))
    return dict(exact=True, bytes=size, anonymous_sha256=digest, save_s=round(write_s,4),
                load_s=round(load_s,4), stress_s=round(stress_s,4), peak_bytes=peak)


def profile(ready):
    from . import model, smoke
    require(torch.cuda.device_count()==1 and torch.cuda.get_device_name(0)=="NVIDIA L40S")
    torch.use_deterministic_algorithms(True)
    return dict(deterministic=True, engine=sha(Path(model.__file__)), calibration=sha(Path(__file__)),
                fixture=sha(Path(smoke.__file__)), torch=torch.__version__, device="NVIDIA L40S",
                source="original formal fixtures only", student_uses=[], arms={a:compare(a,ready) for a in SHAPES})
