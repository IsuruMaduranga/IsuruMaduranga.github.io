#!/usr/bin/env python3
"""Chapter 9 data: the toy's best validation loss as a function of (a) how
much training text it sees and (b) how big it is. Six training runs of the
epilogue's gpt.py, ~20 minutes on a laptop CPU. Writes scaling.csv.

    python3 scaling_sweep.py
"""
import csv, math, time, torch, torch.nn.functional as F
import gpt

torch.manual_seed(0)
text = open("corpus.txt").read()
tok = gpt.Tokenizer().train(text, gpt.VOCAB)
data = torch.tensor(tok.encode(text))
n = int(0.9 * len(data))
val = data[n:]                                       # fixed held-out set for every run

def run(n_embd, frac, steps=1500):
    gpt.N_EMBD = n_embd
    train = data[: int(n * frac)]
    def batch(d):
        ix = torch.randint(len(d) - gpt.BLOCK - 1, (gpt.BATCH,))
        return (torch.stack([d[i:i + gpt.BLOCK] for i in ix]),
                torch.stack([d[i + 1:i + gpt.BLOCK + 1] for i in ix]))
    torch.manual_seed(0)
    model = gpt.GPT(); opt = torch.optim.AdamW(model.parameters(), lr=gpt.LR)
    n_params = sum(p.numel() for p in model.parameters())
    best = float("inf"); t0 = time.time()
    for step in range(steps + 1):
        if step % 100 == 0:
            model.eval()
            with torch.no_grad():
                v = sum(F.cross_entropy(model(x).flatten(0, 1), y.flatten()).item()
                        for x, y in (batch(val) for _ in range(20))) / 20
            model.train(); best = min(best, v)
        x, y = batch(train)
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        opt.zero_grad(); loss.backward(); opt.step()
    print(f"n_embd={n_embd:4d} params={n_params:9,d} train_tokens={len(train):7,d}  best val {best:.3f}  ({time.time()-t0:.0f}s)", flush=True)
    return n_params, len(train), best

with open("scaling.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["sweep", "n_embd", "params", "train_tokens", "best_val"])
    for frac in (0.1, 0.3, 1.0):                     # (a) more data, same model
        p, t, b = run(128, frac); w.writerow(["data", 128, p, t, f"{b:.4f}"]); f.flush()
    for n_embd in (32, 64, 256):                     # (b) bigger model, same data (128 done above)
        p, t, b = run(n_embd, 1.0); w.writerow(["model", n_embd, p, t, f"{b:.4f}"]); f.flush()
print("wrote scaling.csv")
