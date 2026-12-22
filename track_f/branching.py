"""F06. A single family of recursive datatypes, split by invariant before instantiation."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path
import subprocess
from . import pilot as p
from .construct import split

CONTEXT = """inductive Fork where
  | leaf : Nat → Fork
  | join : Fork → Fork → Fork
open Fork
def leaves : Fork → Nat
  | leaf _ => 1
  | join l r => leaves l + leaves r
def nodes : Fork → Nat
  | leaf _ => 0
  | join l r => nodes l + nodes r + 1
def depth : Fork → Nat
  | leaf _ => 0
  | join l r => max (depth l) (depth r) + 1
def mirror : Fork → Fork
  | leaf n => leaf n
  | join l r => join (mirror r) (mirror l)
def graft (t u : Fork) : Fork :=
  match t with
  | leaf _ => u
  | join l r => join (graft l u) (graft r u)
def flatten : Fork → List Nat
  | leaf n => [n]
  | join l r => flatten l ++ flatten r
"""
FAMILIES = (
    "balance",
    "graft-height",
    "graft-mass",
    "mirror-depth",
    "mirror-graft",
    "flatten-mirror",
    "graft-associativity",
    "height-bound",
    "graft-flatten",
    "mirror-involution",
)
DEFS = "graft, depth, mirror, leaves, nodes, flatten"
CONTROLS = dict(grind=" by grind", induction=f" by induction t <;> simp_all [{DEFS}]")


def design():
    return {k: split("branching/" + k) for k in FAMILIES}


def render(key):
    p.require(design()[key] == "train")
    # Only training invariants have realizations.
    variables, claim, rewrite, close = {
        "balance": ("", "leaves t = nodes t + 1", "leaves, nodes", "omega"),
        "graft-height": (
            " u",
            "depth (graft t u) = depth t + depth u",
            "depth, graft",
            "omega",
        ),
        "graft-mass": (
            " u",
            "leaves (graft t u) = leaves t * leaves u",
            "leaves, graft, Nat.add_mul",
            "",
        ),
        "mirror-graft": (
            " u",
            "mirror (graft t u) = graft (mirror t) (mirror u)",
            "mirror, graft",
            "",
        ),
        "flatten-mirror": (
            "",
            "flatten (mirror t) = (flatten t).reverse",
            "flatten, mirror, List.reverse_append",
            "",
        ),
        "graft-associativity": (
            " u v",
            "graft (graft t u) v = graft t (graft u v)",
            "graft",
            "",
        ),
        "mirror-involution": ("", "mirror (mirror t) = t", "mirror", ""),
    }[key]
    head = f"(t{variables} : Fork) : {claim} :="
    proof = f" by\n  induction t with\n  | leaf n => simp [{rewrite}]\n  | join l r hl hr =>\n    simp only [{rewrite}, hl, hr]"
    if close:
        proof += " <;> " + close
    return head, proof


def verify(head, proof):
    p.guard()
    source = (
        "import Init\nset_option maxHeartbeats 80000\nset_option autoImplicit false\n"
        + CONTEXT
        + "theorem candidate "
        + head
        + proof
        + "\n#print axioms candidate\n"
    )
    try:
        job = subprocess.run(
            p.command(),
            input=source,
            text=True,
            capture_output=True,
            env={},
            cwd=p.WORK,
            timeout=10,
        )
    except subprocess.TimeoutExpired:
        return "timeout"
    if (
        job.returncode == 0
        and p.accepted(job.stdout, "candidate")
        and not job.stderr
        and "sorry" not in job.stdout
    ):
        return "ok"
    p.require("error:" in job.stdout)
    return "rejected"


def run():
    from tokenizers import Tokenizer

    p.guard()
    p.runtime()
    p.require(p.sha(p.BWRAP) == p.PIN and p.sha(p.VOCAB) == p.TOKENIZER)
    p.require(len(os.sched_getaffinity(0)) <= 4)
    p.require(
        p.WORK.resolve() == p.WORK
        and p.WORK.stat().st_uid == os.getuid()
        and not p.WORK.stat().st_mode & 0o077
    )
    lock = (p.WORK / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    ledger = [line.split("\t") for line in p.LEDGER.read_text().splitlines()[1:]]
    p.require(sum(float(r[3]) for r in ledger if r[1].startswith("track-f")) + 480 < 3600)
    code = p.sha(Path(__file__))
    root = p.WORK / ("branching_" + code)
    root.mkdir(exist_ok=True)
    spec = p.write(
        root / "plan.json",
        dict(
            families=design(),
            code=code,
            engine=p.sha(Path(p.__file__)),
            splitter=p.sha(Path(p.gen.__file__)),
            lean=p.sha(p.LEAN),
            vocab=p.TOKENIZER,
            credit="Codex original synthetic",
            teacher=None,
            uses=[],
            rights="pending",
            training_authorization=False,
            release=False,
            context=p.pin(CONTEXT.encode()),
            controls=CONTROLS,
        ),
    )

    def check(key):
        head, proof = render(key)
        path = root / (key + ".json")
        if path.exists():
            row = json.loads(path.read_bytes())
            p.require((row["key"], row["head"], row["proof"]) == (key, head, proof))
            return row
        outcomes = {}
        for tag, answer in dict(reference=proof, **CONTROLS).items():
            status = verify(head, answer)
            if status == "ok":
                p.require(verify(head, answer) == "ok")
            outcomes[tag] = status
        row = dict(key=key, head=head, proof=proof, outcomes=outcomes)
        p.guard()
        p.write(path, row)
        return row

    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(check, [k for k, v in design().items() if v == "train"]))
    p.guard()
    tok = Tokenizer.from_file(str(p.VOCAB))
    size = lambda s: len(tok.encode(s, add_special_tokens=False).ids)
    good = [r for r in rows if r["outcomes"]["reference"] == "ok"]
    hard = [r for r in good if all(r["outcomes"][c] == "rejected" for c in CONTROLS)]
    receipt = dict(
        plan=spec,
        rows=p.pin(p.encode(rows)),
        families=len(rows),
        reserved=len(FAMILIES) - len(rows),
        context_once=size(CONTEXT),
        verified=len(good),
        distinct_answers=len({r["proof"] for r in good}),
        input=sum(size("theorem candidate " + r["head"]) for r in good),
        answer=sum(size(r["proof"]) for r in good),
        beyond_controls=len(hard),
        beyond_answer=sum(size(r["proof"]) for r in hard),
        outcomes={
            k: dict(Counter(r["outcomes"][k] for r in rows)) for k in ("reference", *CONTROLS)
        },
        uses=[],
        admitted=0,
    )
    print(p.write(root / "receipt.json", receipt), receipt)
    print([r["key"] for r in rows if r not in good])
