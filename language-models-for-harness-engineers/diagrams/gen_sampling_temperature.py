#!/usr/bin/env python3
"""Chapter 15 figure: the same next-token distribution (GPT-2, after
'The capital of France is') reshaped by temperature, with the top-p = 0.9
cutoff marked.

Regenerate: python3 gen_sampling_temperature.py   (needs ../../models/gpt2/)
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpt"))
from v3_forward import load_safetensors, gpt2, softmax
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR

W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors")); tok = GPT2Tokenizer()
prompt = "The capital of France is"
logits = gpt2(np.array(tok.encode(prompt)), W)[-1]
K = 12
fig, axes = plt.subplots(1, 3, figsize=(12, 3.9), dpi=150, sharey=False)
for ax, T in zip(axes, (0.5, 1.0, 1.5)):
    p = softmax(logits / T); order = np.argsort(p)[::-1]
    top = order[:K]; cum = np.cumsum(p[order])
    n_nucleus = int(np.searchsorted(cum, 0.9) + 1)
    colors = ["#2471a3" if i < n_nucleus else "#bdc3c7" for i in range(K)]
    ax.bar(range(K), p[top], color=colors)
    ax.set_xticks(range(K)); ax.set_xticklabels([repr(tok.decode([int(i)]))[1:-1] for i in top], rotation=60, ha="right", fontsize=7.5)
    ax.set_title(f"temperature {T}\ntop token {p[top[0]]:.2f} · top-p 0.9 nucleus: {n_nucleus:,} tokens", fontsize=9)
    ax.set_ylabel("probability" if T == 0.5 else ""); ax.grid(True, axis="y", alpha=0.25); ax.tick_params(length=0)
    if n_nucleus <= K:
        ax.axvline(n_nucleus - 0.5, color="#c0392b", lw=1, ls="--")
        ax.text(n_nucleus - 0.4, ax.get_ylim()[1] * 0.9, "top-p 0.9 cutoff", fontsize=7.5, color="#c0392b")
fig.suptitle(f"One model, one prompt ('{prompt}'), three pickers. Blue = inside the nucleus.", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "sampling_temperature.png"), bbox_inches="tight")
print("wrote sampling_temperature.png")
