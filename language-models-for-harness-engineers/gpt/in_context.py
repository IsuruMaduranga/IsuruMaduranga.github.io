#!/usr/bin/env python3
"""Chapter 9: in-context learning on the real GPT-2. The weights do not
change between the two prompts below. One worked example in the prompt is
enough to move the answer from fifth place to first.

    python3 in_context.py
"""
import os
import numpy as np
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR
from v3_forward import load_safetensors, gpt2, softmax

W = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors"))
tok = GPT2Tokenizer()

def ask(prompt, answer):
    probs = softmax(gpt2(np.array(tok.encode(prompt)), W)[-1])
    order = np.argsort(probs)[::-1]
    a = tok.encode(answer)[0]
    rank = int(np.where(order == a)[0][0]) + 1
    top = ", ".join(f"{tok.decode([int(i)])!r} {probs[i]:.3f}" for i in order[:3])
    print(f"{prompt!r}\n    p({answer!r}) = {probs[a]:.3f}, rank {rank}.  top 3: {top}")

ask("The capital of France is", " Paris")
ask("The capital of Italy is Rome. The capital of France is", " Paris")
ask("The capital of Japan is", " Tokyo")
ask("The capital of Italy is Rome. The capital of Japan is", " Tokyo")
