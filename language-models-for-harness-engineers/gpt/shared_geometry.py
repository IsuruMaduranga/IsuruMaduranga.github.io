#!/usr/bin/env python3
"""Chapter 19: do two models that never met agree on which words are close?

Model A is GPT-2 (OpenAI, 2019): trained to predict the next token, 768
numbers per token. Model B is all-MiniLM-L6-v2 (2021): a small sentence
embedder from a different lab, with a different tokenizer and a different
training objective, 384 numbers per token. The script takes the words both
vocabularies hold as one token and asks two questions of the two embedding
tables:

1. Do a word's nearest neighbours in A overlap its nearest neighbours in B?
2. Can ONE matrix, fitted on some words, carry B's vector for a word it has
   never seen to the right place in A's space?

Fetches model B's weights (91 MB) into models/minilm/ on first run.

    python3 shared_geometry.py
"""
import json, os, struct, urllib.request
import numpy as np
from gpt2_tokenizer import GPT2Tokenizer, GPT2_DIR
from v3_forward import load_safetensors

BASE = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/"
DEST = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models", "minilm"))
os.makedirs(DEST, exist_ok=True)
for name in ("model.safetensors", "vocab.txt"):
    if not os.path.exists(os.path.join(DEST, name)):
        urllib.request.urlretrieve(BASE + name, os.path.join(DEST, name))

def read_tensor(path, name):
    """One float32 tensor out of a safetensors file (the file also holds integer buffers)."""
    with open(path, "rb") as f:
        (n,) = struct.unpack("<Q", f.read(8))
        meta = json.loads(f.read(n))[name]
        a, b = meta["data_offsets"]
        f.seek(8 + n + a)
        return np.frombuffer(f.read(b - a), dtype=np.float32).reshape(meta["shape"])

tok = GPT2Tokenizer()
A_all = load_safetensors(os.path.join(GPT2_DIR, "model.safetensors"))["wte.weight"]
B_all = read_tensor(os.path.join(DEST, "model.safetensors"), "embeddings.word_embeddings.weight")
b_vocab = {w: i for i, w in enumerate(open(os.path.join(DEST, "vocab.txt"), encoding="utf-8").read().split("\n"))}

# Words both models hold as a single token: lower-case, letters only, three or more of them.
words, a_ids, b_ids = [], [], []
for i in range(A_all.shape[0]):
    piece = tok.decode([i])
    w = piece[1:]
    if piece.startswith(" ") and w.isascii() and w.isalpha() and w.islower() and len(w) >= 3 and w in b_vocab:
        words.append(w); a_ids.append(i); b_ids.append(b_vocab[w])
print(f"GPT-2 table {A_all.shape}, MiniLM table {B_all.shape}, shared single-token words: {len(words):,}")

def unit(M):
    M = M - M.mean(0)
    return M / np.linalg.norm(M, axis=1, keepdims=True)

A, B = unit(A_all[a_ids]), unit(B_all[b_ids])
K = 10

def neighbours(M):
    sims = M @ M.T
    np.fill_diagonal(sims, -np.inf)
    return np.argsort(-sims, axis=1)[:, :K]

nA, nB = neighbours(A), neighbours(B)
overlap = lambda x, y: np.mean([len(set(p) & set(q)) / K for p, q in zip(x, y)])
rng = np.random.default_rng(0)
perm = rng.permutation(len(words))
relabel = np.argsort(perm)                              # B with its words shuffled: same table, wrong labels
print(f"\n1. nearest-{K} neighbours, same word in both models")
print(f"   overlap, real pairing:     {overlap(nA, nB):.3f}")
print(f"   overlap, shuffled pairing: {overlap(nA, relabel[nB[perm]]):.3f}")
for w in ("king", "river", "happy", "doctor"):
    i = words.index(w)
    print(f"   {w:7} GPT-2:  {' '.join(words[j] for j in nA[i][:6])}")
    print(f"   {'':7} MiniLM: {' '.join(words[j] for j in nB[i][:6])}")

# 2. One matrix from B's space to A's, fitted by least squares on 80% of the words.
order = rng.permutation(len(words))
cut = int(0.8 * len(words))
fit, held = order[:cut], order[cut:]
M, *_ = np.linalg.lstsq(B[fit], A[fit], rcond=None)    # 384 x 768 numbers: the whole "projector"
mapped = B[held] @ M
mapped /= np.linalg.norm(mapped, axis=1, keepdims=True)
rank = (-(mapped @ A.T)).argsort(axis=1)               # search ALL shared words in GPT-2's space
hit = lambda k: np.mean([held[i] in rank[i, :k] for i in range(len(held))])
print(f"\n2. one {M.shape[0]} x {M.shape[1]} matrix, fitted on {cut:,} words, tested on {len(held):,} it never saw")
print(f"   MiniLM vector -> matrix -> nearest GPT-2 word is the same word: {hit(1):.3f}")
print(f"   ... is among the nearest 5: {hit(5):.3f}     (picking at random: {1 / len(words):.4f})")
wrong = rng.permutation(cut)                            # control: fit the matrix on mismatched pairs
Mx, *_ = np.linalg.lstsq(B[fit], A[fit][wrong], rcond=None)
print(f"   control, matrix fitted on mismatched pairs: "
      f"{np.mean(((B[held] @ Mx) @ A.T).argmax(axis=1) == held):.3f}")
for i in range(6):
    print(f"   {words[held[i]]:12} -> {' '.join(words[j] for j in rank[i, :4])}")
