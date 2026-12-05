#!/usr/bin/env python3
"""Chapter 18 figure: where GPT-2's 124 million weights actually are. Nearly
all of them sit in a narrow band around zero, which is why 16 levels (4 bits)
per block, with one scale per block, lose so little.

Regenerate: python3 gen_weight_histogram.py   (needs ../../models/gpt2/)
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpt"))
from v3_forward import load_safetensors
from gpt2_tokenizer import GPT2_DIR

W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors"))
mats = np.concatenate([v.ravel() for k, v in W.items() if k.endswith(".weight") and v.ndim == 2 and not k.startswith("w")])
print(f"{mats.size:,} matrix weights (embeddings excluded); |w| < 0.1 for {np.mean(np.abs(mats) < 0.1) * 100:.1f}%; max |w| = {np.abs(mats).max():.2f}")

# one 32-weight block, quantized to 4 bits the simple way: scale = max|w| in the block, 16 levels
rng = np.random.default_rng(0)
block = mats[rng.integers(0, mats.size, 32)]
scale = np.abs(block).max() / 7
levels = np.arange(-8, 8) * scale
q = np.clip(np.round(block / scale), -8, 7) * scale
print(f"example block: scale {scale:.4f}, mean abs rounding error {np.abs(q - block).mean():.4f} ({np.abs(q - block).mean() / np.abs(block).mean() * 100:.0f}% of mean |w|)")

fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 4.2), dpi=150, gridspec_kw={"width_ratios": [1.3, 1]})
ax.hist(mats, bins=400, range=(-0.5, 0.5), color="#2471a3", lw=0)
ax.set_yscale("log"); ax.set_xlabel("weight value"); ax.set_ylabel("count (log scale)")
ax.set_title(f"All {mats.size / 1e6:.0f}M matrix weights in GPT-2: {np.mean(np.abs(mats) < 0.1) * 100:.0f}% are within ±0.1", fontsize=10)
ax.grid(True, alpha=0.25)
bx.scatter(block, np.zeros(32) + 0.05, s=18, color="#2471a3", label="32 real weights (one block)", zorder=3)
bx.scatter(q, np.zeros(32) - 0.05, s=18, color="#c0392b", marker="s", label="the same 32, snapped to 16 levels", zorder=3)
for lv in levels:
    bx.axvline(lv, color="#c0392b", lw=0.6, alpha=0.35)
for a, b in zip(block, q):
    bx.plot([a, b], [0.05, -0.05], color="#7f8c8d", lw=0.5, alpha=0.6)
bx.set_yticks([]); bx.set_ylim(-0.4, 0.4); bx.set_xlabel("weight value")
bx.set_title(f"4-bit quantization of one block: 16 levels, one scale ({scale:.3f})", fontsize=10)
bx.legend(frameon=False, fontsize=8, loc="upper left"); bx.grid(True, axis="x", alpha=0.25)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "weight_histogram.png"), bbox_inches="tight")
print("wrote weight_histogram.png")
