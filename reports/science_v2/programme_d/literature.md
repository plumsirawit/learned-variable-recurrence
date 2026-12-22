# Programme D: literature and prior-art assessment (draft, 22 Dec 2026)

**Scope:** recurrence over *depth* (one shared block stack applied repeatedly), with higher-order or conditioned
transitions.

**Sources:** citations are from memory, and no web search was run for this draft. Titles and years should be
checked before external use; entries we are unsure of are marked "(verify)".

## 1. Weight-shared depth and halting

- **Universal Transformer** (Dehghani et al., 2019): shared layers applied repeatedly, with ACT halting
  (Graves, 2016). This is the prior art for our R and R-LN. Adaptive duration is family H.
- **PonderNet** (Banino et al., 2021): probabilistic halting with a prior on the number of steps.
- **Looped transformers:**
  - Giannou et al. (2023), *Looped transformers as programmable computers*: expressivity;
  - Yang et al. (2024), *Looped transformers are better at learning learning algorithms*: input injection at every
    loop;
  - Fan et al. (2024), *Looped transformers for length generalization* (verify): adaptive number of loops;
  - Saunshi et al. (2025), *Reasoning with latent thoughts* (verify): looped depth vs unique depth on reasoning.
- **Recurrent-depth language model** (Geiping et al., 2025, *Scaling up test-time compute with latent reasoning*):
  - prelude / core / coda structure, randomized training depth, truncated backpropagation;
  - **re-injection of the prelude output into every core pass.**
  - Our R-LN lacks that injection. It is the most direct missing control for the depth-extrapolation failure
    (objections D1).
- **Easy-to-hard extrapolation:**
  - Schwarzschild et al. (2021), *Can you learn an algorithm?*;
  - Bansal et al. (2022), *End-to-end algorithm synthesis with recurrent networks: logical extrapolation without
    overthinking*: "recall" (re-concatenate the input at every iteration) plus a progressive loss removed
    "overthinking", the degradation at large depth.
  - This is the closest prior art to the Lean stage-1 observation: depth 6 was worse than depth 3, with continued
    drift.
- **Deep equilibrium models** (Bai et al., 2019): solve for a fixed point; Anderson acceleration uses a *history*
  of iterates, which relates to families A and C. Jacobian regularization stabilizes the fixed points (Bai et al.,
  2021).

## 2. Second-order and multistep transitions (families A–C)

- **Heavy-ball momentum** (Polyak, 1964): x[t+1] = x[t] − η∇f + β(x[t] − x[t−1]), the template for family A.
- **Momentum ResNets** (Sander et al., 2021): second-order residual dynamics, invertible, memory-efficient.
- **LM-ResNet** (Lu et al., 2018, *Beyond finite layer neural networks*): linear multistep residual
  x[t+1] = (1 − k)x[t] + k·x[t−1] + F(x[t]), with learned k. This is family A with a fixed form; family C
  generalizes it.
- **MomentumRNN** (Nguyen et al., 2020) and **heavy-ball neural ODEs** (Xia et al., 2021) (verify): momentum
  across *time* steps, improving gradient flow.

**Gap:** we know of no work testing second-order *depth* recurrence for depth extrapolation in a weight-shared
Transformer **with a normalized carried state**. The novelty claim must stay this narrow.

## 3. Loop-specific and conditioned operators (families D and E)

- **Relaxed recursive transformers** (Bae et al., 2024, verify): a shared block plus per-loop LoRA. This is direct
  prior art for family D.
- **LoRA** (Hu et al., 2021); **HyperNetworks** (Ha et al., 2016); dynamic convolution and conditional computation.
- **MoEUT** (Csordás et al., 2024, verify): a mixture-of-experts universal transformer that recovers parameter
  efficiency.
- **Family E** (W[t] = W₀ + U diag(g[t]) Vᵀ, with g from the state) is a low-rank, state-conditioned hypernetwork,
  closely related to gated low-rank adapters and to fast weights (Schmidhuber, 1992; Ba et al., 2016).

## 4. Hierarchical and multi-timescale recurrence (families F and G)

- **Hierarchical Reasoning Model** (Wang et al., 2025, verify): two coupled recurrent modules at slow and fast
  timescales, trained with one-step gradient approximations.
- **Tiny Recursive Model** (Jolicoeur-Martineau, 2025, verify): a simpler single-network recursion that reportedly
  matches or beats HRM on puzzle tasks.
- **Clockwork RNN** (Koutník et al., 2014); hierarchical multiscale RNN (Chung et al., 2017).
- **Project-internal:** the LVR Gate II / Gate III hypotheses (sequential and hierarchical compositions), revisited
  under family G.

## 5. Latent memory across tokens and variable duration (family H)

- **Feedback Transformer** (Fan et al., 2020): the top layer's memory is fed back into the next token. It loses
  parallel teacher-forced training.
- **Coconut** (Hao et al., 2024): continuous latent "thoughts" between tokens.
- **Mixture-of-Recursions** (Bae et al., 2025, verify): per-token recursion depth with routing.

**Risk for H:** state carried across generated tokens changes training from parallel to sequential. Any leakage of
future-token information through a training shortcut (for example a state computed with teacher-forced future
context) must be tested explicitly.

## 6. Bearing on our evidence

| Our observation | Prior-art reading |
|---|---|
| R-LN at 5M: best dev NLL, no fixed point, about 4° of steady rotation per iteration, worse at depth 6 | "Overthinking" without input recall (Bansal et al., 2022); no injection (unlike Geiping et al., 2025) |
| Carried LN was the active ingredient for synthetic depth extrapolation (isolation 2×2) | Normalization bounds the state but does not anchor its direction |
| Lean search: R-LN about equal to dense at matched depth | Typical of looped models at small scale; gains, where reported, are on algorithmic tasks |

**Implication.** Before momentum (A), the strongest baseline modification is **input injection**:
H[t+1] = LN(R(H[t] + P(emb))) or a learned mix. Prior art says it addresses exactly the failure we saw. A test of
A against R-LN without an injection control risks attributing to momentum what injection would do better.
