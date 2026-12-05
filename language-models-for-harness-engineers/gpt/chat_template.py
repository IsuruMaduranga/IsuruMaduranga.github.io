#!/usr/bin/env python3
"""Chapter 10: what the model reads when you send a JSON array with a tool
in it. Takes the chat template that an open model publishes (Qwen2.5,
Apache 2.0), renders one request through it, and counts the tokens.

Needs jinja2 (the template language chat templates are written in) and
tokenizers. Fetches two small files into models/qwen/ on first run.

    python3 chat_template.py
"""
import json, os, urllib.request
import jinja2
from tokenizers import Tokenizer

BASE = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/resolve/main/"
DEST = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "models", "qwen"))
os.makedirs(DEST, exist_ok=True)
for name in ("tokenizer_config.json", "tokenizer.json"):
    if not os.path.exists(os.path.join(DEST, name)):
        urllib.request.urlretrieve(BASE + name, os.path.join(DEST, name))

template = json.load(open(os.path.join(DEST, "tokenizer_config.json")))["chat_template"]
render = jinja2.Environment(trim_blocks=True, lstrip_blocks=True).from_string(template).render
tok = Tokenizer.from_file(os.path.join(DEST, "tokenizer.json"))
count = lambda text: len(tok.encode(text, add_special_tokens=False).ids)

# The request, as a harness would build it: one tool, one finished tool round.
tools = [{"type": "function", "function": {
    "name": "read_file", "description": "Read a file from the project.",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}}]
messages = [
    {"role": "system", "content": "You are a terse coding assistant."},
    {"role": "user", "content": "What does main.py print?"},
    {"role": "assistant", "content": "", "tool_calls": [
        {"type": "function", "function": {"name": "read_file", "arguments": {"path": "main.py"}}}]},
    {"role": "tool", "content": "print('hello')"},
]

text = render(messages=messages, tools=tools, add_generation_prompt=True)
print(text)
print("-" * 60)
ids = tok.encode(text, add_special_tokens=False).ids
marker = lambda s: tok.token_to_id(s)
print(f"{len(ids)} tokens in all; "
      f"{sum(i in (marker('<|im_start|>'), marker('<|im_end|>')) for i in ids)} of them are the two turn markers")
no_tools = render(messages=messages[:2], tools=None, add_generation_prompt=True)
with_tools = render(messages=messages[:2], tools=tools, add_generation_prompt=True)
print(f"system + user with no tool: {count(no_tools)} tokens; with one tool defined: {count(with_tools)} tokens")
for s in ("<|im_start|>", "<|im_end|>", "<tool_call>", "</tool_call>", "<tool_response>"):
    print(f"  {s!r:18} -> {tok.encode(s, add_special_tokens=False).ids}")
