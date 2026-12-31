"""Check whether the pinned proto checker can run in this host environment."""
from lean_corpus.lean import inspect,LeanFailure
from .control import start
from .verify import LIBS


if __name__=='__main__':
    start()
    try:
        r=inspect('theorem pilot : True := by trivial',
                  dict(toolchain='leanprover/lean4:v4.37.0-rc2'),
                  dict(lean_path=LIBS.split(':'),memory_mb=32768,parse_timeout=40))
    except LeanFailure as e:
        print(str(e)[:285])
        raise SystemExit(1)
    print(r['errors'],len(r['targets']))
