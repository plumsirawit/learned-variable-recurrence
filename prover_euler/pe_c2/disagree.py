"""Train-on-disagreement weights (C2 arm 1): how far System 1 (the policy's ranking of candidates at an
expansion) disagrees with System 2's verdict (search + Lean).

For one expansion with candidates [(tactic, policy_logprob, verdict)], verdict in
{"proof" (on the verified proof path), "fail" (Lean error / dead end), "open" (no verdict)}:
  * q = softmax of the candidates' policy log-probs over the candidate set (System 1's belief);
  * a proof-path step the policy ranked low is a disagreement: d_proof = rank / (n - 1), i.e. 0 for the
    top-ranked candidate and 1 for the lowest-ranked;
  * a failed candidate the policy ranked high is a disagreement: d_fail = q_i / max(q);
  * open candidates: d = 0.
Weight w = 1 + alpha * d. Unlike the GRPO advantage, d depends on the policy's own ranking, not on the group's
mean reward: a proof step ranked first carries d = 0 although its advantage is maximal.
"""
import math


def disagreement(cands):
    n = len(cands)
    if n == 0:
        return []
    lps = [c[1] for c in cands]
    mx = max(lps)
    z = sum(math.exp(l - mx) for l in lps)
    q = [math.exp(l - mx) / z for l in lps]
    order = sorted(range(n), key=lambda i: -lps[i])
    rank = {i: r for r, i in enumerate(order)}
    qmax = max(q)
    out = []
    for i, (_, _, v) in enumerate(cands):
        if v == "proof":
            out.append(rank[i] / (n - 1) if n > 1 else 0.0)
        elif v == "fail":
            out.append(q[i] / qmax)
        else:
            out.append(0.0)
    return out


def weights(cands, alpha=1.0):
    return [1.0 + alpha * d for d in disagreement(cands)]
