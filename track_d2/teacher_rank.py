"""Teacher ranking over fixed Lean programs. No free-form code can cross this interface."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path
import sys
import time

from . import teacher_pilot as pilot
from . import production as q
from .teacher_files import confirm, WORK, ROOT, MODEL, private, require

PROGRAMS = (
    "simp_all",
    "norm_num",
    "nlinarith",
    "linarith",
    "tauto",
    "decide",
    "ext <;> simp",
    "ext <;> grind",
    "constructor <;> aesop",
    "intro <;> simp_all",
    "intros <;> grind",
    "simp_all <;> aesop",
    "simp <;> ring",
    "simp_all <;> omega",
    "congr <;> grind",
    "funext <;> simp",
)
LABELS = "ABCDEFGHIJKLMNOP"
RANK = WORK / "ranking.json"


def binding():
    base = pilot.binding()
    del base["max_new"], base["greedy"]
    return dict(base, ranking=q.sha(Path(__file__)), programs=list(PROGRAMS), k=2)


def rank():
    spec = binding()
    pilot.active()
    require(not RANK.exists() and confirm() == 16397444892)
    lock = (ROOT / "gpu.lock").open("ab")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    import transformers
    import torch

    require(torch.__version__ == spec["torch"] and transformers.__version__ == spec["transformers"])
    opts = dict(local_files_only=True, trust_remote_code=False)
    tokenizer = transformers.AutoTokenizer.from_pretrained(MODEL, padding_side="left", **opts)
    labels = [tokenizer.encode(c, add_special_tokens=False) for c in LABELS]
    require(all(len(a) == 1 for a in labels))
    model = transformers.AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, use_safetensors=True, **opts
    ).eval()
    gpu = os.environ["CUDA_VISIBLE_DEVICES"]
    data = json.loads(pilot.INPUT.read_bytes())
    menu = "\n".join(f"{c}. {p}" for c, p in zip(LABELS, PROGRAMS, strict=True))
    prompts = []
    for _, head in data["rows"]:
        msg = (
            "Choose the Lean 4 tactic most likely to close this proof. Reply with one letter.\n"
            + head
            + " by\n  sorry\n"
            + menu
        )
        prompts.append(
            tokenizer.apply_chat_template(
                [dict(role="user", content=msg)],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
        )
    pilot.acquire(gpu)
    model.to("cuda:0")
    choices = []
    start = time.monotonic()
    with torch.inference_mode():
        for i in range(0, len(prompts), pilot.BATCH):
            pilot.active()
            require(not pilot.occupants(gpu))
            x = tokenizer(
                prompts[i : i + pilot.BATCH],
                return_tensors="pt",
                padding=True,
                add_special_tokens=False,
            ).to("cuda:0")
            require(x.input_ids.shape[1] < 4096)
            y = model(**x, use_cache=False, logits_to_keep=1).logits[:, -1, [a[0] for a in labels]]
            require(torch.isfinite(y).all().item())
            choices.extend(y.argsort(dim=-1, descending=True, stable=True)[:, :2].tolist())
    wall = time.monotonic() - start
    q.atomic(RANK, dict(spec=spec, choices=choices, wall=wall))
    print("ranked", len(choices), wall, torch.cuda.max_memory_allocated(), flush=True)


def render(i):
    require(type(i) is int and 0 <= i < len(PROGRAMS))
    return " by " + PROGRAMS[i]


def verify():
    from .residual import cohort

    jobs, targets, data = cohort()
    require(json.loads(pilot.INPUT.read_bytes()) == data)
    raw = json.loads(private(RANK).read_bytes())
    require(raw["spec"] == binding())
    q.isolated.controls()
    dest = WORK / "rank_check"
    dest.mkdir(exist_ok=True)
    private(dest)
    parent = q.sha(RANK)

    def one(job):
        j, (u, ids) = job
        pilot.active()
        require(len(ids) == len(set(ids)) == 2)
        lines, r = jobs[u]
        path = dest / f"{j}.json"
        base = dict(parent=parent, uid=u, actions=ids)
        if not path.exists():
            attempts = []
            for i in ids:
                pilot.active()
                result = q.isolated.paired(
                    (lines, dict(r, body=render(i))), None, time.monotonic() + 45, targets[u]
                )
                attempts.append(result)
            q.atomic(path, dict(base, attempts=attempts))
        x = json.loads(private(path).read_bytes())
        require(all(x[k] == v for k, v in base.items()) and len(x["attempts"]) == 2)
        for a, i in zip(x["attempts"], ids, strict=True):
            target = q.symbolic_report.outcome(a)
            require(not target or target == targets[u])
            for new, check in enumerate(a["checks"]):
                text, name = q.isolated.prefix(
                    lines, dict(r, body=render(i)), None, bool(new), preserve=True
                )
                require(q.digest(text + "#check " + name + "\n") == check["source"])
        return [a["status"] for a in x["attempts"]], q.sha(path)

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, enumerate(zip(targets, raw["choices"], strict=True))))
    counts = Counter(s for statuses, _ in results for s in statuses)
    successes = sum("pass" in statuses for statuses, _ in results)
    q.atomic(
        WORK / "rank_receipt.json",
        dict(parent=parent, counts=counts, successes=successes, results=results, uses=[]),
    )
    print(counts, successes, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["rank"]:
        rank()
    elif sys.argv[1:] == ["verify"]:
        verify()
    else:
        raise ValueError("stage")
