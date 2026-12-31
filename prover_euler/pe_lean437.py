"""Lean 4.37 compatibility shim for the bundle harness (4.37 re-baseline). The bundle files stay byte-identical;
apply() rebinds two module-level names at runtime:

1. Import block: mktemp/search treat only leading `import X` lines as the header. Mathlib 0c200c9b files are modules
   (`module`, `public import`, `meta import`), so the regex also accepts those lines. Plain-import targets such as
   miniF2F match exactly as before.
2. Cold verifier: search._verify counts "declaration uses 'sorry'" (Lean <= 4.24 quoting). Lean 4.37 prints
   "declaration uses `sorry`", so the count would read 0. That silently disables the check where the expected count
   is 0, and fails every PutnamBench proof (expected count = its sorried solution stubs). The shim rewrites the
   4.37 form to the old form in the verifier's subprocess output, so the bundle's rule applies unchanged.
"""
import re
import subprocess
import types

IMPORT_437 = re.compile(r"^\s*((public\s+)?(meta\s+)?import\s+\S+|module\s*$)")


def _run_norm(*a, **k):
    p = subprocess.run(*a, **k)
    for attr in ("stdout", "stderr"):
        v = getattr(p, attr, None)
        if isinstance(v, str):
            setattr(p, attr, v.replace("declaration uses `sorry`", "declaration uses 'sorry'"))
    return p


def apply(search_mod, mktemp_mod):
    mktemp_mod._IMPORT = IMPORT_437
    search_mod._IMPORT = IMPORT_437
    proxy = types.SimpleNamespace(**{n: getattr(subprocess, n) for n in dir(subprocess) if not n.startswith("__")})
    proxy.run = _run_norm
    search_mod.subprocess = proxy
