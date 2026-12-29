"""Pilot V priority hook: the ONE bundle-specific adapter of the ribeiro pilots (spec V §5).

install_value_priority(ts, scorer, lam) must make TheoremSearch `ts` key every newly created node s by
    key(s) = <the bundle's own key for s> + lam * scorer.logv(goals of s)
with the bundle's sign convention (if the heap pops the smallest cost = -cum_logprob, subtract instead), leaving the
root, the reexpand penalty, tie-breaking and everything else unchanged. It is written by LVR Ribeiro against the
bundle's search.py (which Science cannot read on swart), as a subclass or a wrapper of the single method/line that
computes a child's priority, and reviewed by Science before spec V Amendment 1 names the commit.
Acceptance (spec V §7.1): with lam = 0 the hooked search reproduces the unhooked search's events and outcomes on
8 Valid targets per parent (rp_tests.identity_check)."""


def install_value_priority(ts, scorer, lam):
    raise NotImplementedError("bind to TheoremSearch's child-priority computation (spec V §5; Amendment 1)")
