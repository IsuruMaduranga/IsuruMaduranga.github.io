#!/usr/bin/env python3
"""Appendix D figure: the logit lens. At every layer, take the residual
stream, apply the final norm and the unembedding as if the model stopped
there, and read off the most likely next token. The prediction is built up
along the stack, not produced at the end.

Regenerate: python3 gen_logit_lens.py   (needs ../../models/gpt2/)
"""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpt"))
from v3_forward import load_safetensors, layers, softmax, layer_norm, attention, mlp
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR

W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors")); tok = GPT2Tokenizer()
SENT = "The capital of Italy is Rome. The capital of Spain is"
ids = tok.encode(SENT); T = len(ids)
x = W["wte.weight"][ids] + W["wpe.weight"][np.arange(T)]; states = [x.copy()]
for p in layers(W):
    x = x + attention(layer_norm(x, p["ln_1.weight"], p["ln_1.bias"]), p)
    x = x + mlp(layer_norm(x, p["ln_2.weight"], p["ln_2.bias"]), p); states.append(x.copy())
E = W["wte.weight"]
final = softmax(layer_norm(states[-1], W["ln_f.weight"], W["ln_f.bias"]) @ E.T)
final_top = final.argmax(-1)
grid_txt = np.empty((13, T), dtype=object); grid_p = np.zeros((13, T))
for L, s in enumerate(states):
    p = softmax(layer_norm(s, W["ln_f.weight"], W["ln_f.bias"]) @ E.T)
    for t in range(T):
        grid_txt[L, t] = tok.decode([int(p[t].argmax())]).strip() or "␣"
        grid_p[L, t] = p[t, final_top[t]]                 # how much this layer already believes the final answer

fig, ax = plt.subplots(figsize=(12, 6.2), dpi=150)
im = ax.imshow(grid_p, cmap="Blues", vmin=0, vmax=1, aspect="auto")
for L in range(13):
    for t in range(T):
        ax.text(t, L, grid_txt[L, t][:9], ha="center", va="center", fontsize=6.5,
                color="white" if grid_p[L, t] > 0.55 else "#333", family="monospace")
ax.set_xticks(range(T)); ax.set_xticklabels([s.replace(" ", "␣") for s in tok.pieces(ids)], rotation=45, ha="right", fontsize=8)
ax.set_yticks(range(13)); ax.set_yticklabels(["embed"] + [f"after L{i}" for i in range(1, 13)], fontsize=8)
ax.set_xlabel("position (input token)"); ax.set_ylabel("residual stream read through the unembedding at this layer")
ax.set_title(f"Logit lens on GPT-2: the top next-token guess at every layer and position for\n“{SENT}”  (colour = probability given to the final layer's answer)", fontsize=10)
ax.tick_params(length=0)
fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02, label="P(final answer) at this layer")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "logit_lens.png"), bbox_inches="tight")
print("wrote logit_lens.png; last position by layer:", list(grid_txt[:, -1]))
