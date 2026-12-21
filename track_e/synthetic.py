"""Independent expected inputs and observable outputs for the public synthetic fixture only."""

from pathlib import Path
import subprocess
import tempfile
from .wire import identity, digest, require

PINS = dict(
    lean="leanprover/lean4:v4.37.0-rc2",
    dependencies={},
    release_sha256="21f6c1950765a2fcfd34d9925904fe0032f85ca0601df147037b38b3fe0a1ce6",
    lean_sha256="d42bdbe506509e88ecadfef183c0df6f55ddb4dd0c7a9933cb224000c0688490",
)
ENV = "environment-v1-" + identity(PINS)
RENDER = "lean-core-prefix-v1"
SWAP = "theorem fixture_swap (P Q : Prop) (h : P ∧ Q) : Q ∧ P"
PROP = "∀ (a b : Nat), a + b = b + a"
STATEMENT = "theorem fixture_sum : " + PROP
TACTIC = "apply And.intro"
BODY = "by\n  apply And.intro\n  exact h.right\n  exact h.left"
PRE = "P Q : Prop\nh : P ∧ Q\n⊢ Q ∧ P"
POST = "case left\nP Q : Prop\nh : P ∧ Q\n⊢ Q\n\ncase right\nP Q : Prop\nh : P ∧ Q\n⊢ P"


def expected_checks():
    fixed = {}
    for label, name in [
        ("original", "fixture_swap"),
        ("fresh", "fixture_swap_fresh"),
        ("trace", "fixture_swap"),
    ]:
        goal = SWAP.replace("fixture_swap", name)
        body = BODY
        prefix = ""
        if label == "trace":
            body = body.replace(TACTIC, "trace_state\n  " + TACTIC + "\n  trace_state")
            prefix = PRE + "\n" + POST + "\n"
        fixed[label] = dict(
            source=f"{goal} := {body}\n#print axioms {name}\n",
            output=prefix + f"'{name}' does not depend on any axioms\n",
        )
    fixed["statement"] = dict(source=f"#check ({PROP})\n", output=f"{PROP} : Prop\n")
    return fixed


def replay(lean):
    # Only fixed literals assembled above, no bytes from the payload or issuer.
    compiler = Path(lean).resolve(strict=True)
    require(digest(compiler.read_bytes()) == PINS["lean_sha256"], "compiler")
    with tempfile.TemporaryDirectory() as wd:
        for check in expected_checks().values():
            p = subprocess.run(
                [
                    "/usr/bin/prlimit",
                    "--as=8589934592",
                    "--cpu=30",
                    "--",
                    str(compiler),
                    "-j1",
                    "--stdin",
                ],
                input=check["source"].encode(),
                capture_output=True,
                cwd=wd,
                env={"LANG": "C.UTF-8"},
                timeout=45,
            )
            require(
                p.returncode == 0 and not p.stderr and p.stdout == check["output"].encode(),
                "synthetic_replay",
            )
    return identity(expected_checks())


def expected(commit):
    rows = {}
    source = "source-v1-" + identity(
        dict(dataset_name="synthetic", revision=commit, license_refs=["fixture_only"])
    )
    for k, prompt, target, checks, result in [
        ("statement", STATEMENT, None, ["statement"], "elaborated"),
        ("proof", SWAP + " := ", BODY, ["original", "fresh"], "valid"),
        ("transition", SWAP + " := by\n  ", TACTIC, ["trace"], "checked_step"),
    ]:
        header = STATEMENT if k == "statement" else SWAP
        name = header.split()[1]
        problem = "problem-v1-" + identity(
            dict(source=header + " := by sorry", target=name, environment=ENV)
        )
        proof = "proof-v1-" + identity(dict(problem=problem, term=BODY)) if target else None
        fields = dict(
            family_id="family-v1-" + identity(header),
            environment_id=ENV,
            kind=k,
            input_lean=prompt,
            target_lean=target,
            problem_id=problem,
            proof_id=proof,
        )
        context = digest(b"")
        eid = "example-v1-" + identity(dict(fields, context_sha256=context, render_policy_id=RENDER))
        evidence = dict(
            example_id=eid,
            problem_id=problem,
            proof_id=proof,
            checks={c: expected_checks()[c] for c in checks},
        )
        if k == "transition":
            evidence.update(before=PRE, after=POST, span=[5, 5 + len(TACTIC.encode())])
        original = header if not target else SWAP + " := " + BODY
        audit = dict(
            example_id=eid,
            source_id=source,
            source_revision=commit,
            location="fixture/" + name,
            rights="synthetic",
            permitted_use="fixture_only",
            split="fixture",
            exclusion="synthetic_only",
            teacher="none",
            semantic_review="formal_origin",
            original_sha256=digest(original.encode()),
            rendered_sha256=identity([prompt, target]),
            context_sha256=context,
            checker_environment=ENV,
            result=result,
            axioms="[]",
            receipt_sha256=identity(evidence),
        )
        rows[k] = (dict(fields, example_id=eid), audit, evidence)
    return rows
