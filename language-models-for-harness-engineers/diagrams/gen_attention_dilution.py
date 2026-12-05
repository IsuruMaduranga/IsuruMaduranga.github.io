#!/usr/bin/env python3
"""Chapter 14 figure: what happens to attention as the context grows. Run
GPT-2 on prefixes of the harness book from 16 to 1024 tokens and, at the
last position, measure across all 144 heads: the sharpest lookup (mean of
each head's max weight), the weight dumped on token 0 (the attention sink),
and the previous-token head from chapter 7, which should not care.

Regenerate: python3 gen_attention_dilution.py   (needs ../../models/gpt2/; ~1 min)
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpt"))
from v3_forward import load_safetensors, layers, softmax, layer_norm, mlp, N_HEAD
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR

W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors")); tok = GPT2Tokenizer()
book = tok.encode(open(os.path.join(HERE, "..", "gpt", "corpus.txt")).read())

def last_row_weights(ids):
    """Attention weights of the LAST position, every layer and head: (12, 12, T)."""
    T = len(ids); x = W["wte.weight"][ids] + W["wpe.weight"][np.arange(T)]; rows = []
    for p in layers(W):
        h = layer_norm(x, p["ln_1.weight"], p["ln_1.bias"])
        qkv = h @ p["attn.c_attn.weight"] + p["attn.c_attn.bias"]; q, k, v = np.split(qkv, 3, axis=-1)
        sp = lambda m: m.reshape(T, N_HEAD, -1).transpose(1, 0, 2); q, k, v = sp(q), sp(k), sp(v)
        scores = q @ k.transpose(0, 2, 1) / np.sqrt(k.shape[-1])
        scores = np.where(np.triu(np.ones((T, T), dtype=bool), k=1), -1e10, scores)
        w = softmax(scores); rows.append(w[:, -1, :])
        out = (w @ v).transpose(1, 0, 2).reshape(T, -1) @ p["attn.c_proj.weight"] + p["attn.c_proj.bias"]
        x = x + out; x = x + mlp(layer_norm(x, p["ln_2.weight"], p["ln_2.bias"]), p)
    return np.array(rows)

lengths = [16, 32, 64, 128, 256, 512, 1024]
sharp, sink, prev = [], [], []
for T in lengths:
    r = last_row_weights(book[:T])                     # (12 layers, 12 heads, T)
    sharp.append(r.max(-1).mean()); sink.append(r[:, :, 0].mean()); prev.append(r[4, 11, -2])
    print(f"T={T:5d}: mean max weight {sharp[-1]:.3f}   mean weight on token 0 {sink[-1]:.3f}   L4H11 on previous token {prev[-1]:.3f}", flush=True)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
ax.plot(lengths, prev, marker="o", lw=2, color="#27ae60", label="previous-token head (layer 4, head 11): weight on token t−1")
ax.plot(lengths, sharp, marker="o", lw=2, color="#2471a3", label="all 144 heads: mean of each head's largest weight")
ax.plot(lengths, sink, marker="o", lw=2, color="#c0392b", label="all 144 heads: mean weight on the first token (the sink)")
ax.set_xscale("log", base=2); ax.set_xticks(lengths); ax.set_xticklabels([str(l) for l in lengths])
ax.set_xlabel("context length (tokens of the harness book before the position measured)"); ax.set_ylabel("attention weight at the last position")
ax.set_title("More context, thinner attention: GPT-2's last position as the window fills", fontsize=11)
ax.legend(frameon=False, fontsize=8.5, loc="lower left"); ax.grid(True, alpha=0.25); ax.set_ylim(0, 1.05)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "attention_dilution.png"))
print("wrote attention_dilution.png")
