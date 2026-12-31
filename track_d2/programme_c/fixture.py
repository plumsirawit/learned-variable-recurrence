"""Numerical comparison with pinned, synthetic Science JSON. No optimizer or data pipeline."""
import json
import subprocess
from hashlib import sha256

from .limits import check
from .model import tg, torch, encode, structure, Policy
from ..cpu_budget import require

REV = "20d52e98bc601781cdee152b8a4406b05645ff7278dc33af1dba4e316b3a3584"
MANIFEST = "6a10224f2998663bd87be395eac5da5b49176b294babc167bd8f78db299022c2"
LAYOUTS = {"dense_L4": "D4-42M", "dense_L8": "D8-42M", "rln": "R-LN-42M", "g4": "G4-42M"}


def read(name, digest):
    check()
    ref = REV + ":reports/science_v2/programme_c/portable/" + name
    raw = subprocess.check_output(["git", "show", ref], timeout=10)
    require(sha256(raw).hexdigest() == digest)
    return json.loads(raw)


def delta(actual, reference):
    expected = torch.tensor(reference, dtype=torch.float32)
    require(expected.numel() == actual.numel() and expected.ndim == 1)
    diff = (actual.detach().flatten() - expected).abs().max().item()
    require(diff <= 1e-5)
    return diff


def compare(layout, vocab, data):
    # Use the real production forward, substituting only the reference's tiny shape.
    arm = LAYOUTS[layout]
    model = Policy.__new__(Policy)
    nv = len(vocab) + 4
    tg.TacGen.__init__(model, nv, d=32, h=2, ffn=64,
                      L=8 if layout == "dense_L8" else 4, maxlen=1394)
    model.arm, model.vocab = arm, vocab
    if layout == "rln":
        model.loop_ln = torch.nn.LayerNorm(32)
    state = {k:torch.tensor(v["values"], dtype=torch.float32).view(v["shape"])
             for k,v in data["parameters"].items()}
    require(torch.equal(state["emb.weight"], state["head.weight"]))
    model.load_state_dict(state, strict=True)
    ids, keep, tgt = (torch.tensor(data[k]) for k in ("ids","keep","tgt"))
    if layout == "g4":
        require(structure(ids, vocab).int().tolist() == data["struct_mask"])
    ref = data["train"]
    model.train()
    model.r_now = ref["r"]
    logits = model(ids, keep=keep)
    loss = torch.nn.functional.cross_entropy(logits.flatten(0,1), tgt.flatten())
    loss.backward()
    require(set(ref["grads"]) == set(dict(model.named_parameters())))
    grad = max(delta(p.grad, ref["grads"][k]) for k,p in model.named_parameters())
    error = abs(loss.item()-ref["loss"])
    require(error <= 1e-6)
    ev = {}
    require(set(data["eval"]) == ({"1","3","6"} if layout=="rln" else {"default"}))
    with torch.no_grad():
        for key, case in data["eval"].items():
            # Production evaluation always uses r=3. Exercise other depths through
            # the same forward's explicit depth path with gradients disabled.
            model.train(key in ("1", "6"))
            if model.training:
                model.r_now = int(key)
            out = model(ids, keep=keep)
            ev[key] = delta(out, case["logits"])
            err = abs(torch.nn.functional.cross_entropy(out.flatten(0,1),tgt.flatten()).item()-case["loss"])
            require(err <= 1e-6)
            error = max(error,err)
    return dict(train_logits=delta(logits,ref["logits"]), gradients=grad,
                max_loss_error=error, eval_logits=ev, parameters=len(ref["grads"]))


def run():
    files = read("MANIFEST.json",MANIFEST)["files"]
    def fixture(name):
        return read(name,files[name])
    vocab = fixture("alphabet.json")["vocab"]
    cases = fixture("encode_cases.json")["cases"]
    kept = 0
    for c in cases:
        raw = c["tactic_raw"] if "tactic_raw" in c else c["tactic"]
        try:
            ids, length = encode(c["goal"], raw, vocab)
        except ValueError:
            require(not c["kept"])
        else:
            require(c["kept"] and ids == c["ids"] and length == c["prompt_len"])
            kept += 1
    require(0 < kept < len(cases))
    layouts = {k:compare(k,vocab,fixture("fixture_"+k+".json")) for k in LAYOUTS}
    check()
    return dict(science=REV, manifest=MANIFEST, torch=torch.__version__, cases=len(cases),
                kept=kept, exact_mask=True, layouts=layouts, optimizer_steps=0)
