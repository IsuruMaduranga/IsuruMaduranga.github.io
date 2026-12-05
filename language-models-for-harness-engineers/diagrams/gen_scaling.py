#!/usr/bin/env python3
"""Chapter 9 figure: the toy's scaling laws, such as they are. Left: same
model, more training text. Right: same text, bigger model. Data from
../gpt/scaling.csv, written by ../gpt/scaling_sweep.py (six runs, ~20 min).

Regenerate: python3 gen_scaling.py
"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "gpt", "scaling.csv"))))
data = sorted([r for r in rows if r["sweep"] == "data"], key=lambda r: int(r["train_tokens"]))
full = [r for r in rows if r["sweep"] == "data" and int(r["n_embd"]) == 128 and r is data[-1]]
model = sorted([r for r in rows if r["sweep"] == "model"] + full, key=lambda r: int(r["params"]))

fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.3), dpi=150)
xs = [int(r["train_tokens"]) for r in data]; ys = [float(r["best_val"]) for r in data]
ax.plot(xs, ys, marker="o", lw=2, color="#2471a3")
for x, y in zip(xs, ys):
    ax.annotate(f"{y:.2f}", (x, y), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8, color="#2471a3")
ax.set_xscale("log"); ax.set_xlabel("training tokens (same 809k-parameter model)"); ax.set_ylabel("best validation loss")
ax.set_title("More text, lower loss: 10%, 30%, 100% of the harness book", fontsize=10); ax.grid(True, alpha=0.25)

xs = [int(r["params"]) for r in model]; ys = [float(r["best_val"]) for r in model]
bx.plot(xs, ys, marker="o", lw=2, color="#c0392b")
for r, x, y in zip(model, xs, ys):
    bx.annotate(f"{y:.2f}\n(width {r['n_embd']})", (x, y), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8, color="#c0392b")
bx.set_xscale("log"); bx.set_xlabel("parameters (same 83k training tokens)"); bx.set_ylabel("best validation loss")
bx.set_title("Bigger model, same tiny text: where the data runs out", fontsize=10); bx.grid(True, alpha=0.25)
lo, hi = min(min(a.get_ylim()) for a in (ax, bx)), max(max(a.get_ylim()) for a in (ax, bx))
for a in (ax, bx): a.set_ylim(lo, hi + 0.25)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "scaling.png"))
print("wrote scaling.png", [(r["sweep"], r["n_embd"], r["train_tokens"], r["best_val"]) for r in rows])
