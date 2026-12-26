"""D8 pilot on already verified, training-only (rendered_goal, tactic) pairs.

No file discovery, evaluation, dispatch, or credential handling. The caller
supplies the current eligibility/resource guard and private checkpoint writer.
The split digest must bind ordered rows, encoding, and the pilot recipe.
"""
import math
from .model import Policy, encode, tg, torch
from .sampler import stream


def fit(rows, *, split_digest, device, guard, save, progress, resume=None):
    """save(state) must synchronously commit and verify a private checkpoint."""
    def check():
        if guard() is False:
            raise RuntimeError("pilot guard rejected this step")

    check()
    device = torch.device(device)
    if not split_digest or len(rows) < 16:
        raise ValueError("need a bound split and at least one full update")
    total = 4 * len(rows) // 64
    vocab = tg.build_vocab(rows)
    if not vocab:
        raise ValueError("empty training vocabulary")
    specs = ("D8-42M", 1, split_digest, len(rows), total, vocab)
    if resume is not None and resume["specs"] != specs:
        raise ValueError("pilot checkpoint mismatch")
    data = [encode(g, t, vocab) for g, t in rows]
    lengths = [len(s) for s, _ in data]
    check()
    torch.manual_seed(1)
    model = Policy("D8-42M", vocab).to(device).train()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, betas=(.9, .95), weight_decay=.01)
    cursor = 0
    if resume is not None:
        cursor = resume["step"]
        if type(cursor) is not int or not 0 <= cursor <= total:
            raise ValueError("bad optimizer cursor")
        model.load_state_dict(resume["model"])
        opt.load_state_dict(resume["optimizer"])
    warmup = max(1, min(1000, total // 10))
    for step, indexes in enumerate(stream(lengths, 1, cursor), cursor + 1):
        check()
        lr = 3e-4 * min(1., step / warmup) * (.55 + .45 * math.cos(math.pi * step / total))
        opt.param_groups[0]["lr"] = lr
        opt.zero_grad(set_to_none=True)
        examples = [data[i] for i in indexes]
        labels = sum(len(s) - p for s, p in examples)
        running = torch.zeros((), device=device)
        for offset in range(0, 64, 8):
            ids, targets = tg.batchify(examples[offset:offset + 8], device)
            with torch.autocast(device.type, dtype=torch.bfloat16, enabled=device.type == "cuda"):
                logits = model(ids)
                loss = torch.nn.functional.cross_entropy(
                    logits.flatten(0, 1), targets.flatten(), reduction="sum") / labels
            loss.backward()
            running += loss.detach()
        value = running.item()
        if not math.isfinite(value):
            raise ArithmeticError("nonfinite loss")
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        check()
        opt.step()
        if step in (1, total) or step % 500 == 0:
            check()
            save(dict(specs=specs, step=step, model=model.state_dict(),
                      optimizer=opt.state_dict()))
        progress(step, total, value)
    return total
