#!/usr/bin/env python3
"""Chapter 15: structured output on the real GPT-2. Before each pick, every
token that would take the text outside the grammar gets probability zero,
so only JSON of one fixed shape can come out.

The grammar here is {"city": "<letters and spaces>"}. The checker works on
text, not tokens, because one token can cover several grammar symbols.

    python3 constrained.py
"""
import os, re
import numpy as np
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR
from v3_forward import load_safetensors
from v5_generate import gpt2_step

HEAD, TAIL = '{"city": "', '"}'
FULL = re.compile(r'\{"city": "[A-Za-z][A-Za-z ]*"\}')

def is_prefix(s):
    """True if s can still grow into a string the grammar accepts."""
    if len(s) <= len(HEAD):
        return HEAD.startswith(s)
    if not s.startswith(HEAD):
        return False
    value, _, rest = s[len(HEAD):].partition('"')            # the value, then whatever follows its closing quote
    closed = '"' in s[len(HEAD):]
    if not re.fullmatch(r"[A-Za-z ]*", value) or value.startswith(" "):
        return False
    return (not closed) or (value != "" and '"}'.startswith('"' + rest))

def generate(prompt, W, tok, pieces, constrained, n=12):
    ids = tok.encode(prompt)
    caches = [{"k": None, "v": None} for _ in range(12)]
    logits = gpt2_step(np.array(ids), W, caches, pos=0)
    out, kept, chosen = "", [], []
    for _ in range(n):
        if constrained:
            allowed = np.array([is_prefix(out + p) for p in pieces])   # the grammar, as a mask over the vocabulary
            kept.append(int(allowed.sum()))
            logits = np.where(allowed, logits, -np.inf)                 # forbidden tokens can never be picked
        nxt = int(logits.argmax())
        out += pieces[nxt]; ids.append(nxt); chosen.append(pieces[nxt])
        if constrained and FULL.fullmatch(out):
            break
        logits = gpt2_step(np.array([nxt]), W, caches, pos=len(ids) - 1)
    return out, kept, chosen

if __name__ == "__main__":
    W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors"))
    tok = GPT2Tokenizer()
    pieces = [tok.decode([i]) for i in range(50257)]
    for prompt in ["The capital of France is Paris. As JSON: ",
                   "The capital of France, as JSON: ",
                   "The capital of Australia, as JSON: "]:
        free, _, _ = generate(prompt, W, tok, pieces, constrained=False)
        text, kept, chosen = generate(prompt, W, tok, pieces, constrained=True)
        print(f"{prompt!r}\n  free:        {free!r}\n  constrained: {text!r}\n"
              f"  tokens it picked: {chosen}\n"
              f"  tokens allowed at each step, of 50,257: {kept}")
