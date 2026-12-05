#!/usr/bin/env python3
"""Chapter 13 figure: time to generate 16 tokens with and without a KV cache,
as the prompt grows. Without the cache every step re-runs the whole prompt,
so cost grows with prompt length; with it, only the prefill does.

Regenerate: python3 gen_kv_cache_timing.py   (needs ../../models/gpt2/; ~2 min)
"""
import os, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpt"))
from v3_forward import load_safetensors, gpt2
from v5_generate import gpt2_step
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR

W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors")); tok = GPT2Tokenizer()
book = tok.encode(open(os.path.join(HERE, "..", "gpt", "corpus.txt")).read())
N_NEW = 16
lengths = [32, 64, 128, 256, 512]
no_cache, cache, prefill = [], [], []
for L in lengths:
    ids = book[:L]
    t = time.time(); seq = list(ids)
    for _ in range(N_NEW):
        seq.append(int(gpt2(np.array(seq), W)[-1].argmax()))
    no_cache.append(time.time() - t)
    t = time.time(); caches = [{"k": None, "v": None} for _ in range(12)]
    logits = gpt2_step(np.array(ids), W, caches, pos=0); tp = time.time() - t
    seq = list(ids)
    for _ in range(N_NEW):
        nxt = int(logits.argmax()); seq.append(nxt)
        logits = gpt2_step(np.array([nxt]), W, caches, pos=len(seq) - 1)
    cache.append(time.time() - t); prefill.append(tp)
    print(f"prompt {L:4d}: no cache {no_cache[-1]:5.1f}s   cache {cache[-1]:5.1f}s (prefill {tp:.1f}s)   {no_cache[-1]/cache[-1]:.1f}x", flush=True)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
ax.plot(lengths, no_cache, marker="o", lw=2, color="#c0392b", label="no cache: re-run the whole sequence every step")
ax.plot(lengths, cache, marker="o", lw=2, color="#2471a3", label="KV cache: prefill once, then one token per step")
ax.plot(lengths, prefill, marker=".", lw=1, ls="--", color="#2471a3", alpha=0.7, label="of which: the prefill")
for L, a, b in zip(lengths, no_cache, cache):
    ax.annotate(f"{a/b:.1f}x", (L, a), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=8, color="#c0392b")
ax.set_xscale("log", base=2); ax.set_xticks(lengths); ax.set_xticklabels([str(l) for l in lengths])
ax.set_xlabel("prompt length (tokens)"); ax.set_ylabel(f"seconds to generate {N_NEW} tokens (NumPy GPT-2, laptop CPU)")
ax.set_title("The KV cache pays in proportion to the prompt", fontsize=11)
ax.legend(frameon=False, fontsize=9, loc="upper left"); ax.grid(True, alpha=0.25); ax.set_ylim(0, None)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "kv_cache_timing.png"))
print("wrote kv_cache_timing.png")
