"""Score only the newly fitted E19 models. Reuse existing E17 pilot checks."""
import sys
from .control import start
from .density_fit import inputs, new_runs
from .recipe_eval import evaluate


def main(seed):
    start()
    meta,bundle = inputs(seed,'cpu')
    draws = bundle['draws']
    del bundle
    # For seen action ID counts, G copies T's supervised rows in exact order.
    # H and C are unsupervised streams, excluded from supervised exposure.
    draws['G'] = draws['T']
    evaluate(f'density-{seed}',new_runs(seed),meta,draws)


if __name__=='__main__':
    main(int(sys.argv[1]))
