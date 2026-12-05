#!/usr/bin/env python3
"""Chapter 3 figure: GPT-2's embedding table, projected to two dimensions.

Left: the static table. Twenty-six tokens from four groups, unit-normalised, projected with
PCA from 768 dimensions to 2. Tokens used in similar contexts land together,
and the king->queen and Paris->France directions are roughly parallel to
man->woman and Berlin->Germany.

Right: the same table, read backwards. The vector the network produces at
the end of "The capital of <country> is" is compared against every row; the
row it points at most is the model's next-token guess. Same token " is" at
the end of each sentence; different vector, because of what came before.

Regenerate: python3 gen_embedding_space.py   (needs ../../models/gpt2/)
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.transforms

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpt"))
from v3_forward import load_safetensors, layers, layer_norm, attention, mlp, softmax
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR

W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors"))
tok = GPT2Tokenizer()
E = W["wte.weight"]
one = lambda w: tok.encode(w)[0]

GROUPS = {
    "buildings": [" tower", " castle", " bridge", " cathedral", " palace", " temple", " church"],
    "cities":    [" Paris", " London", " Tokyo", " Berlin", " Rome", " Madrid", " Moscow"],
    "royals":    [" king", " queen", " man", " woman", " prince", " princess"],
    "countries": [" France", " Germany", " Italy", " Japan", " Spain", " Russia"],
}
COLORS = {"buildings": "#7f8c8d", "cities": "#2471a3", "royals": "#c0392b", "countries": "#d68910"}

words = [w for g in GROUPS.values() for w in g]
for w in words:
    assert len(tok.encode(w)) == 1, w
X = np.stack([E[one(w)] for w in words])
X = X / np.linalg.norm(X, axis=1, keepdims=True)      # compare directions, not lengths (cosine)
Xc = X - X.mean(0)
_, _, Vt = np.linalg.svd(Xc, full_matrices=False)       # PCA by SVD
P = Xc @ Vt[:2].T

fig, (ax, bx) = plt.subplots(1, 2, figsize=(12.5, 5.6), dpi=150,
                             gridspec_kw={"width_ratios": [1.25, 1]})
i = 0
labels = []                                             # (x, y, text) to place after drawing
for g, ws in GROUPS.items():
    pts = P[i:i + len(ws)]; i += len(ws)
    ax.scatter(pts[:, 0], pts[:, 1], s=28, color=COLORS[g], label=g, zorder=3)
    labels += [(x, y, w.strip()) for (x, y), w in zip(pts, ws)]


def place_labels(ax, labels):
    """Greedy collision-free placement: try offsets around each point, keep the
    first whose text box overlaps neither a placed label nor a data point."""
    fig = ax.figure; fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    placed = []
    pts_disp = ax.transData.transform([(x, y) for x, y, _ in labels])
    point_boxes = [matplotlib.transforms.Bbox.from_bounds(px - 5, py - 5, 10, 10) for px, py in pts_disp]
    offsets = [(5, 4), (5, -9), (-5, 4), (-5, -9), (0, 8), (0, -12), (10, 0), (-10, 0),
               (12, 10), (12, -14), (-12, 10), (-12, -14), (0, 16), (0, -20), (18, 4), (-18, 4)]
    for (x, y, text), pb in zip(labels, point_boxes):
        chosen = None
        for dx, dy in offsets:
            ha = "left" if dx > 0 else "right" if dx < 0 else "center"
            t = ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points",
                            fontsize=7.5, color="#333", ha=ha, va="center")
            bb = t.get_window_extent(renderer).expanded(1.05, 1.15)
            if not any(bb.overlaps(o) for o in placed) and not any(bb.overlaps(q) for q in point_boxes if q is not pb):
                chosen = (t, bb); break
            t.remove()
        if chosen is None:                              # give up gracefully: default offset
            t = ax.annotate(text, (x, y), xytext=(5, 4), textcoords="offset points", fontsize=7.5, color="#333")
            chosen = (t, t.get_window_extent(renderer))
        placed.append(chosen[1])

idx = {w: k for k, w in enumerate(words)}
for a, b in [(" man", " woman"), (" king", " queen"), (" Berlin", " Germany"), (" Paris", " France"), (" Rome", " Italy")]:
    (x0, y0), (x1, y1) = P[idx[a]], P[idx[b]]
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="->", color="#555", lw=1, alpha=0.7))
ax.set_title(f"The table: {len(words)} rows of GPT-2's 50,257, projected 768 → 2 dims (PCA)", fontsize=10)
ax.set_xlabel("first principal direction"); ax.set_ylabel("second principal direction")
ax.legend(frameon=False, fontsize=8, loc="best")
ax.grid(True, alpha=0.2); ax.tick_params(labelsize=7)

# right: the table read backwards, under context
caps = {" France": " Paris", " Germany": " Berlin", " Italy": " Rome", " Japan": " Tokyo",
        " England": " London", " Spain": " Madrid", " Russia": " Moscow"}
def final_vec(text):
    ids = tok.encode(text); x = E[ids] + W["wpe.weight"][np.arange(len(ids))]
    for p in layers(W):
        x = x + attention(layer_norm(x, p["ln_1.weight"], p["ln_1.bias"]), p)
        x = x + mlp(layer_norm(x, p["ln_2.weight"], p["ln_2.bias"]), p)
    return layer_norm(x[-1], W["ln_f.weight"], W["ln_f.bias"])
cap_ids = [one(c) for c in caps.values()]
M = np.zeros((len(caps), len(caps)))
for r, country in enumerate(caps):
    p = softmax(final_vec(f"The capital of{country} is") @ E.T)
    M[r] = [p[c] for c in cap_ids]
im = bx.imshow(M, cmap="Blues", vmin=0, vmax=M.max())
bx.set_xticks(range(len(caps))); bx.set_xticklabels([c.strip() for c in caps.values()], rotation=45, ha="right", fontsize=8)
bx.set_yticks(range(len(caps))); bx.set_yticklabels([f"…of {c.strip()} is" for c in caps], fontsize=8)
for r in range(len(caps)):
    for c in range(len(caps)):
        if M[r, c] >= 0.005:
            bx.text(c, r, f"{M[r, c]:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if M[r, c] > 0.6 * M.max() else "#333")
bx.set_title("The table read backwards: P(next token) for the same\nfinal token ' is', after 'The capital of <country>'", fontsize=10)
bx.set_xlabel("capital-city row compared against"); bx.tick_params(length=0)
fig.colorbar(im, ax=bx, fraction=0.04, pad=0.03, label="probability")
fig.tight_layout()
place_labels(ax, labels)
fig.savefig(os.path.join(HERE, "embedding_space.png"), bbox_inches="tight")
print("wrote embedding_space.png; diagonal:", np.round(np.diag(M), 3))
