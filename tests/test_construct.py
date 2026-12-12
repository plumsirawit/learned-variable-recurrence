import numpy as np
from lvr import data as D
from lvr.construct import PointerChaser


def _check(task, terminal):
    import random
    rng = random.Random(0)
    m = PointerChaser(terminal=terminal)
    gen = D.gen_t1 if task == 1 else D.gen_t4
    xs, ys = [], []
    for h in list(range(1, 17)) * 4:
        ex = gen(rng, h)
        xs.append(ex.tokens); ys.append(ex.label[0])
    lg, _ = m.forward(np.array(xs, dtype=np.int64))
    assert (lg.argmax(-1) == np.array(ys)).all()


def test_t1():
    _check(1, False)


def test_t4():
    _check(4, True)
