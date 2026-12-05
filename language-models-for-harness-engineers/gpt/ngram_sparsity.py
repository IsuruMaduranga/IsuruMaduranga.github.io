#!/usr/bin/env python3
"""Chapter 4: how empty an n-gram table is. Count the distinct runs of n
characters the harness book contains against the number the table has room
for.

    python3 ngram_sparsity.py
"""
text = open("corpus.txt").read()
V = len(set(text))
for n in (2, 3, 4, 5):
    seen = len({text[i:i + n] for i in range(len(text) - n + 1)})
    print(f"{n}-gram table: {V ** n:>13,} entries, {seen:>6,} ever seen ({seen / V ** n:.4%})")
