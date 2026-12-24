"""Guarded runner: draft v2 fixture/reader tests plus the v1 contract tests.

Runs inside the mandatory CPU ledger reservation (reserve + taskset + external
timeout). Synthetic data only; no GPU, no private inputs, no network.
"""
import sys
import unittest

from ..cpu_budget import reserve

SUITES = ("track_d2.programme_c.test_v2_fixture", "track_d2.programme_c.test_split_reader")


def main():
    with reserve("pc_vibe_v2impl", 300, 1):
        loader = unittest.TestLoader()
        results = {}
        for name in SUITES:
            try:
                part = loader.loadTestsFromName(name)
            except Exception as exc:  # import-chain failure is reported, not hidden
                results[name] = "IMPORT-ERROR: %s" % exc
                continue
            result = unittest.TextTestRunner(verbosity=1).run(part)
            results[name] = ("PASS" if result.wasSuccessful() else "FAIL",
                             result.testsRun)
        # The draft v2 suite gates the result; the v1 suite is reported separately
        # (its import chain needs the tokenizers package, absent here).
        v2 = results.get(SUITES[0])
        ok = isinstance(v2, tuple) and v2[0] == "PASS"
        for name, value in results.items():
            print("SUITE", name, value, flush=True)
        print("RESULT", "PASS" if ok else "FAIL", flush=True)
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
