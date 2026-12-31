"""Instrumentation for the R1-only Pilot 1 export. Never emit model inputs."""
import hashlib
import json
import math
import random
import struct
import time

import torch
from torch.nn import functional as F

N = 957632
STEPS = 59852
EXPECTED = {
    1: "a85a17817819acd880237d7b35dd09a87b8e807287af0e90d64aab96104f6b82",
    2: "f3d1bafb20aa2dbd1ba8e27330294c26daf7e2288ee1d654d453105fdfed15ee",
}


def draw(rng, digest):
    # Same _randbelow calls as 64 choices from the original P1 list.
    indices = [rng.choice(range(N)) for _ in range(64)]
    digest.update(struct.pack("<64I", *indices))
    return indices


class Monitor:
    def __init__(self, sp, model, train, dev_b, vocab, out):
        import train_tacgen as tg
        if len(train) != N or len(vocab) != 433 or len(dev_b) != 2000:
            raise ValueError("unexpected input sizes")
        self.expected = EXPECTED[sp["seed"]]
        self.model, self.out = model, out
        self.dev_b = dev_b
        self.train_b = [tg.encode(*row, vocab) for row in random.Random(7).sample(train, 2000)]
        self.rng, self.digest = random.Random(sp["seed"]), hashlib.sha256()
        self.norm_sum = self.opt_ms = 0.0
        self.clips = self.positions = self.supervised = self.padded = 0
        self.a, self.b = (torch.cuda.Event(enable_timing=True) for _ in range(2))
        self.start = time.monotonic()
        self.report(0)

    def draw(self):
        return draw(self.rng, self.digest)

    def step(self, opt, norm, ntot, exs, bts, st):
        value = float(norm)
        if not math.isfinite(value):
            raise ArithmeticError("nonfinite pre-clip norm")
        self.norm_sum += value
        self.clips += int(value + 1e-6 > 1)
        self.positions += sum(len(ids) for ids, _ in exs)
        self.padded += sum(ids.numel() for ids, _ in bts)
        self.supervised += ntot
        self.a.record()
        opt.step()
        self.b.record()
        self.b.synchronize()
        self.opt_ms += self.a.elapsed_time(self.b)
        if st in (100, 300):
            print(json.dumps(dict(step=st, elapsed=time.monotonic()-self.start,
                                  cpu=time.process_time(), row_sha256=self.digest.hexdigest())), flush=True)

    @torch.no_grad()
    def nll(self, batch):
        import train_tacgen as tg
        total = count = 0
        with torch.autocast("cuda", dtype=torch.bfloat16):
            for i in range(0, len(batch), 16):
                ids, tgt = tg.batchify(batch[i:i+16], "cuda")
                total += float(F.cross_entropy(self.model(ids).float().flatten(0, 1),
                                               tgt.flatten(), reduction="sum"))
                count += int((tgt != -100).sum())
        if not math.isfinite(total):
            raise ArithmeticError("nonfinite probe")
        return total / count

    def report(self, st):
        if st == STEPS and self.digest.hexdigest() != self.expected:
            raise ValueError("row stream mismatch")
        was_training = self.model.training
        self.model.eval()
        start = time.monotonic()
        tr, dv = self.nll(self.train_b), self.nll(self.dev_b)
        self.model.train(was_training)
        data = dict(step=st, train_nll=tr, dev_nll=dv, gap=dv-tr, probe_s=time.monotonic()-start,
                    row_sha256=self.digest.hexdigest(), positions=self.positions,
                    supervised=self.supervised, padded=self.padded, clips=self.clips,
                    mean_norm=self.norm_sum/st if st else None, optimizer_ms=self.opt_ms,
                    peak_bytes=torch.cuda.max_memory_allocated(), elapsed=time.monotonic()-self.start)
        with (self.out / "metrics.jsonl").open("a") as f:
            print(json.dumps(data, allow_nan=False), file=f)
