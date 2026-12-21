"""Imported axiom control in private synthetic modules, never an admission route."""

from pathlib import Path
import json
import subprocess
import sys

from . import qualified
from .corpus import sha
from .night import active, OUT
from .release_audit import write
from .replay import LEAN, ALLOWED, AX, accepted, runtime

LIBRARY = """module
public import Init
public section
namespace Control
axiom hiddenFoundation : False
theorem sound : True := by trivial
theorem unsound : True := False.elim hiddenFoundation
end Control
"""
BRIDGE = """module
public import Origin
public section
namespace Control
theorem bridgeGood : True := sound
theorem bridgeBad : True := unsound
end Control
"""


def main(label):
    active()
    runtime()
    if label not in {"axpilot", "axreplica"} or sha(qualified.BIN) != qualified.BUILD:
        raise ValueError("profile")
    root = OUT / label
    root.mkdir(mode=0o700)

    def run(args, src=None):
        active()
        p = subprocess.run(
            args,
            cwd=root,
            text=True,
            input=src,
            capture_output=True,
            env=dict(
                LEAN_SYSROOT=str(LEAN.parent.parent),
                LEAN_PATH=str(root),
                LEAN_NUM_THREADS="1",
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
            timeout=60,
            check=True,
        )
        if p.stderr:
            raise ValueError("stderr")
        return p.stdout

    for name, data in [("Origin", LIBRARY), ("Bridge", BRIDGE)]:
        (root / (name + ".lean")).write_text(data)
        if run([LEAN, "-j1", "-o", name + ".olean", name + ".lean"]):
            raise ValueError("compile")
    observations = {}
    for name, good, module in [
        ("sound", True, "Origin"),
        ("unsound", False, "Origin"),
        ("bridgeGood", True, "Bridge"),
        ("bridgeBad", False, "Bridge"),
    ]:
        for mode in ("module", "legacy"):
            head = (
                "module\npublic import " + module + "\npublic section\n"
                if mode == "module"
                else "import " + module + "\n"
            )
            src = head + "theorem trial : True := Control." + name
            out = run([LEAN, "-j1", "--stdin"], src + "\n#print axioms trial\n")
            matches = AX.findall(out)
            raw = run([qualified.BIN], str(len(src.encode())) + " trial\0" + src + "\n")
            lines = raw.splitlines()
            if (
                len(lines) != 2
                or lines[1] != "D2_COMPLETE"
                or not lines[0].startswith("D2_TARGET ")
            ):
                raise ValueError("lookup")
            info = json.loads(lines[0].removeprefix("D2_TARGET "))
            ax = sorted(info["axioms"])
            expected = [] if good else ["Control.hiddenFoundation"]
            if (
                info["name"] != "trial"
                or info["stop"] != len(src.encode())
                or ax != expected
                or matches != [("trial", ", ".join(expected))]
                or accepted(out, "trial") != good
                or (set(ax) <= ALLOWED) != good
            ):
                raise ValueError("axiom mismatch")
            observations[mode + "_" + name] = dict(admissible=good, axioms=ax)
    receipt = dict(
        code=sha(Path(__file__)),
        compiler=sha(LEAN),
        probe=qualified.BUILD,
        implementation=sha(LEAN.parent.parent / "src/lean/Lean/Util/CollectAxioms.lean"),
        observations=observations,
        synthetic=True,
        uses=[],
        release_approved=False,
    )
    write(root / "receipt.json", receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
