#!/usr/bin/env python3
"""Chapter 1 figure: the bigram model IS this table. P(next char | this char)
for the 28 most common characters in corpus.txt, from counting.

Regenerate: python3 gen_bigram_table.py
"""
import os
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
text = open(os.path.join(HERE, "..", "gpt", "corpus.txt")).read()
common = [c for c, _ in Counter(text).most_common(40) if c.isalpha() or c == " "][:28]
idx = {c: i for i, c in enumerate(common)}
M = np.zeros((len(common), len(common)))
for a, b in zip(text, text[1:]):
    if a in idx and b in idx:
        M[idx[a], idx[b]] += 1
P = M / M.sum(1, keepdims=True)
labels = ["␣" if c == " " else c for c in common]

fig, ax = plt.subplots(figsize=(8.5, 7.5), dpi=150)
im = ax.imshow(P, cmap="Blues", vmin=0, vmax=0.5)
ax.set_xticks(range(len(common))); ax.set_xticklabels(labels, fontsize=8, family="monospace")
ax.set_yticks(range(len(common))); ax.set_yticklabels(labels, fontsize=8, family="monospace")
ax.set_xlabel("next character"); ax.set_ylabel("current character")
for (i, j), v in np.ndenumerate(P):
    if v >= 0.2:
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=6, color="white" if v > 0.35 else "#333")
ax.set_title("The whole model: P(next character | current character), counted from the harness book", fontsize=10)
ax.tick_params(length=0)
fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, label="probability")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "bigram_table.png"), bbox_inches="tight")
row = P[idx["t"]]; top = np.argsort(row)[::-1][:3]
print("wrote bigram_table.png; after 't':", [(labels[k], round(float(row[k]), 2)) for k in top])
