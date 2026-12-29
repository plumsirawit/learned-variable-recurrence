"""Pilot N, DIV (spec §3): first-token draw by Gumbel-Top-k over a multiset with `cap` copies of every token.
Row 0 is greedy (the bundle's rule) and uses one copy of the argmax token; rows 1..k-1 take the top k-1 perturbed
scores log softmax(logits / T)_v + G_{v,j} among the remaining copies. Noise comes from the caller's (seeded) stream."""
import torch


def first_tokens(logits, k, cap, temp=1.0):
    """logits: (V,) fp32 for the prompt's next token. Returns a LongTensor (k,) of first tokens."""
    s = torch.log_softmax(logits.float() / temp, -1)
    V = s.shape[0]
    g0 = int(torch.argmax(logits))                     # greedy row 0, as in the bundle (argmax of log-probs)
    u = torch.rand(V, cap, device=logits.device).clamp_(1e-20, 1 - 1e-7)
    sc = s[:, None] - torch.log(-torch.log(u))         # Gumbel-perturbed scores, cap copies per token
    sc[g0, 0] = float("-inf")                          # one copy of the greedy token is used by row 0
    idx = torch.topk(sc.flatten(), k - 1).indices // cap
    return torch.cat([torch.tensor([g0], device=logits.device), idx])
