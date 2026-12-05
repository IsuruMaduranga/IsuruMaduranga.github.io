#!/usr/bin/env python3
"""Chapter 2 figures. Left: characters per token as the BPE vocabulary grows,
trained on corpus.txt. Right: how many GPT-2 tokens the same sentence costs
in different languages, plus one line of Python.

Regenerate: python3 gen_tokens.py   (needs ../../models/gpt2/)
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpt"))
from v1_tokenizer import train, Tokenizer
from gpt2_tokenizer import GPT2Tokenizer

text = open(os.path.join(HERE, "..", "gpt", "corpus.txt")).read()
sizes = [256, 384, 512, 768, 1024, 2048, 4096]
cpt = []
for v in sizes:
    tok = Tokenizer(train(text, v)); n = len(tok.encode(text)); cpt.append(len(text) / n)
    print(f"vocab {v:5d}: {n:7,d} tokens, {cpt[-1]:.2f} chars/token")

g = GPT2Tokenizer()
samples = [("English", "The model is the brain."),
           ("French", "Le modèle est le cerveau."),
           ("Chinese", "模型就是大脑。"),
           ("Sinhala", "මොඩලය මොළයයි."),
           ("Python", "def call_llm(messages):")]
counts = [(name, len(g.encode(s)), len(s)) for name, s in samples]
for name, n, ch in counts: print(f"{name:8} {n:3d} tokens for {ch} characters")

fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.3), dpi=150)
ax.plot(sizes, cpt, marker="o", lw=2, color="#2471a3", ms=5)
ax.axhline(1, color="#7f8c8d", lw=1, ls="--"); ax.text(sizes[-1], 1.08, "1 byte per token: no merges", ha="right", fontsize=8, color="#7f8c8d")
for v, c in zip(sizes, cpt):
    ax.annotate(f"{c:.2f}", (v, c), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8, color="#2471a3")
ax.set_xscale("log", base=2); ax.set_xticks(sizes); ax.set_xticklabels([str(s) for s in sizes], fontsize=8)
ax.set_xlabel("vocabulary size (256 bytes + merges)"); ax.set_ylabel("characters per token, on the harness book")
ax.set_title("More merges, bigger chunks: the toy BPE on 182 KB of text", fontsize=10)
ax.grid(True, alpha=0.25); ax.set_ylim(0.8, max(cpt) + 0.6)

names = [n for n, _, _ in counts]; vals = [t for _, t, _ in counts]
colors = ["#2471a3"] * 4 + ["#7f8c8d"]
bars = bx.barh(names, vals, color=colors, height=0.6)
for b, (name, n, ch) in zip(bars, counts):
    bx.text(b.get_width() + 0.5, b.get_y() + b.get_height() / 2, f"{n} tokens / {ch} chars", va="center", fontsize=8, color="#333")
bx.invert_yaxis(); bx.set_xlim(0, max(vals) * 1.45)
bx.set_xlabel("GPT-2 tokens for the same sentence, 'The model is the brain.'")
bx.set_title("The language tax: one tokenizer, five inputs", fontsize=10)
bx.grid(True, axis="x", alpha=0.25); bx.tick_params(length=0)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "tokens.png"), bbox_inches="tight")
print("wrote tokens.png")
