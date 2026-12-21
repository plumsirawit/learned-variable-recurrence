"""Local serializer control for the public synthetic reference in Ribeiro 37c37c7."""

import json
from pathlib import Path

from .corpus import sha
from .night import active
from .project_role import probe
from .project_check import BIN, BUILD, SRC
from .release import stamp
from .replay import runtime

TRUE = "3b715ac1f9c94757785a4a071a4e132f39020a804c09fe82d1e61651b0ee8bbb"


def main():
    active()
    runtime()
    if sha(BIN) != BUILD or sha(BIN.with_name("Project.lean")) != SRC:
        raise ValueError("probe")
    keys = []
    for i, stmt in enumerate(
        [
            ": True := by trivial",
            ".{u} (α : Type u) (x : α) : x = x := by rfl",
            ".{v} (β : Type v) (y : β) : y = y := by rfl",
            ".{u} {α : Type u} (x : α) : x = x := by rfl",
            ": (42 : Nat) = 42 := by rfl",
            ": (43 : Nat) = 43 := by rfl",
        ]
    ):
        name = f"controlD{i}"
        text = f"import Init\ntheorem {name}" + ("" if stmt.startswith(".") else " ") + stmt + "\n"
        status, obs = probe("Mathlib/DTwoControl.lean", text, name)
        if status != "ok":
            raise ValueError("synthetic")
        keys.append(obs["target"])
    if (
        keys[0] != TRUE
        or keys[0] != stamp([0, ["const", [None, "True"], []]])
        or keys[1] != keys[2]
        or len(set(keys)) != 5
    ):
        raise ValueError("encoding")
    print(
        json.dumps(
            dict(
                implementation=sha(Path(__file__)),
                probe=BUILD,
                reference=TRUE,
                controls=6,
                classes=len(set(keys)),
                synthetic=keys,
                protected_inputs=0,
                producer_payloads=0,
                uses=[],
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
