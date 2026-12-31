"""F07. Test whether a changing accumulator forces a stronger invariant."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path
import subprocess

from . import pilot as p
from .construct import split

FAMILIES = ("leaf-builder", "sum-worker", "join-depth", "leaf-length")
CONTEXT = """inductive Tree where
  | tip : Nat → Tree
  | fork : Tree → Tree → Tree
open Tree
"""
CONTROLS = ("grind", "induction", "induction_grind", "supplied_invariant")


def design():
    return {key: split("accumulator/" + key) for key in FAMILIES}


def render(key):
    p.require(design()[key] == "train")
    # Each training problem has a different accumulator law and recursion.
    ty, zero, leaf, combine, update, step, invariant, close = {
        "leaf-builder": ("List Nat", "[]", "[n]", "spec l ++ spec r", "n :: a",
                         "worker l (worker r a)", "spec t ++ a", "simp [List.append_assoc]"),
        "sum-worker": ("Nat", "0", "n", "spec l + spec r", "a + n",
                       "worker r (worker l a)", "a + spec t", "omega"),
        "join-depth": ("Nat", "0", "0", "max (spec l) (spec r) + 1", "a",
                       "max (worker l (a + 1)) (worker r (a + 1))", "spec t + a", "omega"),
    }[key]
    context = CONTEXT + f"""def spec : Tree → {ty}
  | tip n => {leaf}
  | fork l r => {combine}
def worker : Tree → {ty} → {ty}
  | tip n, a => {update}
  | fork l r, a => {step}
"""
    head = f"(t : Tree) : worker t {zero} = spec t :="
    law = f"∀ (u : Tree) (a : {ty}), worker u a = " + invariant.replace("spec t", "spec u")
    prefix = f" by\n  have aux : {law} := by\n    intro u a\n    induction u generalizing a"
    end = f"\n  simpa using aux t {zero}"
    ref = (prefix + " with\n    | tip n => simp [worker, spec]\n"
           + "    | fork l r hl hr =>\n      simp only [worker, spec, hl, hr] <;> " + close + end)
    auto = " <;> simp_all [worker, spec, List.append_assoc] <;> first | omega | grind"
    return context, head, dict(reference=ref, grind=" by grind",
                               induction=" by induction t" + auto,
                               induction_grind=" by induction t <;> grind [worker, spec]",
                               supplied_invariant=prefix + auto + end)


def verify(context, head, proof):
    p.guard()
    code = ("import Init\nset_option maxHeartbeats 80000\nset_option autoImplicit false\n"
            + context + "theorem candidate " + head + proof + "\n#print axioms candidate\n")
    try:
        job = subprocess.run(p.command(), input=code, text=True, capture_output=True,
                             cwd=p.WORK, env={}, timeout=10)
    except subprocess.TimeoutExpired:
        return "timeout"
    if job.returncode == 0 and p.accepted(job.stdout, "candidate") and not job.stderr:
        p.require("sorry" not in job.stdout)
        return "ok"
    p.require("error:" in job.stdout)
    if any(k in job.stdout for k in ("unexpected token", "unknown identifier", "unknown tactic",
                                     "invalid field", "failed to synthesize")):
        return "invalid"
    return "rejected"


def run():
    from tokenizers import Tokenizer

    p.guard()
    p.runtime()
    p.require(p.sha(p.BWRAP) == p.PIN and p.sha(p.VOCAB) == p.TOKENIZER)
    p.require(len(os.sched_getaffinity(0)) <= 4 and p.WORK.resolve() == p.WORK)
    p.require(p.WORK.stat().st_uid == os.getuid() and not p.WORK.stat().st_mode & 0o077)
    lock = (p.WORK / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    ledger = [line.split("\t") for line in p.LEDGER.read_text().splitlines()[1:]]
    p.require(sum(float(r[3]) for r in ledger if r[1].startswith("track-f")) + 480 < 3600)
    code = p.sha(Path(__file__))
    root = p.WORK / ("accumulator_" + code)
    root.mkdir(exist_ok=True)
    plan = p.write(root / "plan.json", dict(
        families=design(), code=code, engine=p.sha(Path(p.__file__)), lean=p.sha(p.LEAN),
        splitter=p.sha(Path(p.gen.__file__)), vocab=p.TOKENIZER, controls=CONTROLS,
        teacher=None, credit="Codex original synthetic", rights="pending",
        uses=[], training_authorization=False, release=False))
    tests = []
    for key, role in design().items():
        if role == "train":
            context, head, proofs = render(key)
            tests.extend((key, tag, context, head, proof) for tag, proof in proofs.items())

    def one(test):
        key, tag, context, head, proof = test
        path = root / (key + "-" + tag + ".json")
        if path.exists():
            item = json.loads(path.read_bytes())
            p.require(item["plan"] == plan and item["test"] == list(test))
            return item["result"]
        result = verify(context, head, proof)
        if result == "ok":
            p.require(verify(context, head, proof) == "ok")
        p.guard()
        p.write(path, dict(plan=plan, test=test, result=result))
        return result

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(one, tests))
    p.guard()
    status = {(k, tag): r for (k, tag, *_), r in zip(tests, results, strict=True)}
    tok = Tokenizer.from_file(str(p.VOCAB))
    def size(text):
        return len(tok.encode(text, add_special_tokens=False).ids)

    refs = [(k, c, h, a) for k, tag, c, h, a in tests
            if tag == "reference" and status[k, tag] == "ok"]
    incremental = [r for r in refs if all(status[r[0], tag] == "rejected" for tag in CONTROLS)]
    report = dict(plan=plan, generator=code, cases=p.pin(p.encode(list(zip(tests, results)))),
                  roles=Counter(design().values()), verified=len(refs),
                  outcomes={tag: Counter(r for (_, t), r in status.items() if t == tag)
                            for tag in ("reference", *CONTROLS)},
                  context=sum(size(r[1]) for r in refs), input=sum(size("theorem candidate " + r[2]) for r in refs),
                  answers=sum(size(r[3]) for r in refs), incremental=len(incremental),
                  incremental_answers=sum(size(r[3]) for r in incremental),
                  credit="Codex original synthetic", teacher=None, rights="pending",
                  admitted=0, training=False, release=False, screened=False, uses=[])
    return p.write(root / "receipt.json", report), report
