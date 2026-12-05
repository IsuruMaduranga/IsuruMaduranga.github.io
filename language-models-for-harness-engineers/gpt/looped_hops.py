#!/usr/bin/env python3
"""Looped transformers on a task where depth is the whole difficulty.

The prompt is a table of 32 pointers: slot i holds the node that node i
points to, and the last node of a chain points to itself. After the table
come 32 questions, one per node: "where does the chain from here end?" A
question that sits h pointers from the end takes h lookups.

Three models, all built from gpt.py's Block, all trained on chains of at most
4 pointers, then tested on chains of up to 8:

    1 block,  1 pass
    4 blocks, 1 pass      (the ordinary stack)
    1 block,  4 passes    (the loop: a quarter of the weights)

The looped model is then run with more passes than it was trained with.
About 4 minutes on a laptop CPU.

    python3 looped_hops.py [seed]
"""
import random, sys, time, torch, torch.nn.functional as F
import gpt

N, TRAIN_HOPS, TEST_HOPS = 32, 4, 8
gpt.VOCAB, gpt.BLOCK, gpt.N_EMBD, gpt.N_HEAD, gpt.N_KV_HEAD = 2 * N, 2 * N, 64, 4, 4

class LoopedGPT(gpt.GPT):
    def __init__(self, passes):
        super().__init__(); self.passes = passes
    def forward(self, ids):
        x = self.wte(ids) + self.wpe(torch.arange(ids.shape[1]))
        for _ in range(self.passes):                       # the loop: same blocks, same weights
            for block in self.blocks: x = block(x)
        return self.ln_f(x) @ self.wte.weight.T

def sample(max_hops, rng):
    """Tokens: N pointers, then N questions. Returns (tokens, answers, hops to the end for each question)."""
    order, points_to, hops = rng.sample(range(N), N), {}, {}
    while order:                                           # cut the shuffled nodes into separate chains
        k = rng.randint(1, max_hops + 1)
        chain, order = order[:k], order[k:]
        for j, node in enumerate(chain): points_to[node], hops[node] = (node if j == 0 else chain[j - 1]), j
    def end(node):
        while points_to[node] != node: node = points_to[node]
        return node
    asked = rng.sample(range(N), N)
    return [points_to[i] for i in range(N)] + [N + q for q in asked], [end(q) for q in asked], [hops[q] for q in asked]

def batch(max_hops, rng, size=64):
    x, y, h = zip(*(sample(max_hops, rng) for _ in range(size)))
    return torch.tensor(x), torch.tensor(y), torch.tensor(h)

def accuracy(model, rng):
    """Share of questions answered right, by how many pointers the answer was away."""
    x, y, h = batch(TEST_HOPS, rng, 1000)
    with torch.no_grad(): right = model(x)[:, N:, :N].argmax(-1) == y
    return " ".join(f"{right[h == k].float().mean().item():.2f}" for k in range(TEST_HOPS + 1))

def train(n_layer, passes, seed, steps=3000):
    gpt.N_LAYER = n_layer
    torch.manual_seed(seed); rng = random.Random(seed)
    model = LoopedGPT(passes); opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    t0 = time.time()
    for _ in range(steps):
        x, y, _h = batch(TRAIN_HOPS, rng)
        loss = F.cross_entropy(model(x)[:, N:, :N].flatten(0, 1), y.flatten())
        opt.zero_grad(); loss.backward(); opt.step()
    print(f"{n_layer} block{'s' if n_layer > 1 else ' '} x {passes} pass{'es' if passes > 1 else '  '}  "
          f"{sum(p.numel() for p in model.parameters()):7,d} weights   {accuracy(model, random.Random(123))}"
          f"   ({time.time() - t0:.0f}s)", flush=True)
    return model

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
print(f"trained on chains of up to {TRAIN_HOPS} pointers; share right when the answer is 0..{TEST_HOPS} pointers away")
print(f"{'':31}hops:  " + "    ".join(str(k) for k in range(TEST_HOPS + 1)))
train(1, 1, seed); train(4, 1, seed)
looped = train(1, 4, seed)
print("\nthe looped model again, same weights, run with a different number of passes")
for passes in (2, 4, 6, 8, 10, 12):
    looped.passes = passes
    print(f"  {passes:2d} passes{'':29}{accuracy(looped, random.Random(123))}")
