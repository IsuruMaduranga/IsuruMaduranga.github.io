#!/usr/bin/env python3
"""Looped-transformer data: the epilogue's gpt.py with its stack of blocks
applied more than once. Same weights on every pass, so depth of computation
grows and the parameter count does not. Five training runs, ~15 minutes on a
laptop CPU. Writes looped.csv.

    python3 looped_sweep.py
"""
import copy, csv, time, torch, torch.nn.functional as F
import gpt

class LoopedGPT(gpt.GPT):
    """gpt.GPT, except forward() sends x through the same blocks `passes` times."""
    def __init__(self, passes):
        super().__init__()
        self.passes = passes

    def forward(self, ids, caches=None, pos=0):
        T = ids.shape[1]
        x = self.wte(ids) + self.wpe(torch.arange(pos, pos + T, device=ids.device))
        for p in range(self.passes):                       # the loop: same blocks, same weights
            for i, block in enumerate(self.blocks):
                x = block(x, None if caches is None else caches[p][i])   # each pass keeps its own K and V
        return self.ln_f(x) @ self.wte.weight.T

torch.manual_seed(0)
text = open("corpus.txt").read()
tok = gpt.Tokenizer().train(text, gpt.VOCAB)
data = torch.tensor(tok.encode(text))
n = int(0.9 * len(data))
train, val = data[:n], data[n:]

def batch(d):
    ix = torch.randint(len(d) - gpt.BLOCK - 1, (gpt.BATCH,))
    return (torch.stack([d[i:i + gpt.BLOCK] for i in ix]),
            torch.stack([d[i + 1:i + gpt.BLOCK + 1] for i in ix]))

@torch.no_grad()
def val_loss(model, seed=None):
    if seed is not None: torch.manual_seed(seed)           # same held-out batches for every comparison
    model.eval()
    v = sum(F.cross_entropy(model(x).flatten(0, 1), y.flatten()).item()
            for x, y in (batch(val) for _ in range(20))) / 20
    model.train(); return v

def cache_floats_per_token(model):
    """Prefill 16 tokens with a cache per pass per block and count what was stored."""
    caches = [[{} for _ in model.blocks] for _ in range(model.passes)]
    with torch.no_grad(): model(val[:16][None], caches)
    return sum(c["k"].numel() + c["v"].numel() for p in caches for c in p) // 16

def run(n_layer, passes, steps=1500):
    gpt.N_LAYER = n_layer
    torch.manual_seed(0)
    model = LoopedGPT(passes); opt = torch.optim.AdamW(model.parameters(), lr=gpt.LR)
    n_params = sum(p.numel() for p in model.parameters())
    best, best_step, best_state, t0 = float("inf"), 0, None, time.time()
    for step in range(steps + 1):
        if step % 100 == 0:
            v = val_loss(model)
            if v < best: best, best_step, best_state = v, step, copy.deepcopy(model.state_dict())
        x, y = batch(train)
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        opt.zero_grad(); loss.backward(); opt.step()
    secs = time.time() - t0
    model.load_state_dict(best_state)
    kv = cache_floats_per_token(model)
    print(f"{n_layer} blocks x {passes} passes = {n_layer * passes} block applications  "
          f"params={n_params:8,d}  best val {best:.3f} at step {best_step}  "
          f"cache {kv} floats/token  ({secs:.0f}s)", flush=True)
    return model, [n_layer, passes, n_layer * passes, n_params, f"{best:.4f}", best_step, kv, f"{secs:.0f}"]

with open("looped.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["blocks", "passes", "block_applications", "params", "best_val", "best_step",
                "cache_floats_per_token", "train_seconds"])
    for n_layer, passes in ((4, 1), (1, 1), (1, 4), (2, 2), (4, 2)):
        model, row = run(n_layer, passes); w.writerow(row); f.flush()
        if (n_layer, passes) == (1, 4): looped = model

# Can the loop count be changed after training? Take the 1-block model trained
# with 4 passes and run it with other counts, on the same held-out batches.
print("the 1-block model trained with 4 passes, run with other pass counts:")
with open("looped_passes.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["passes_at_inference", "val_loss"])
    for passes in (1, 2, 3, 4, 5, 6, 8):
        looped.passes = passes
        v = val_loss(looped, seed=0)
        print(f"  {passes} passes: val {v:.3f}"); w.writerow([passes, f"{v:.4f}"])
print("wrote looped.csv, looped_passes.csv")
