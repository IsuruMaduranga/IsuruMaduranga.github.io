#!/usr/bin/env python3
"""Regenerate every quantitative figure. Run from this directory."""
import subprocess, sys
for script in ["gen_bigram_table.py", "gen_tokens.py", "gen_loss_curve.py", "gen_attention_heatmap.py",
               "gen_embedding_space.py", "gen_kv_cache_timing.py", "gen_attention_dilution.py",
               "gen_sampling_temperature.py", "gen_weight_histogram.py", "gen_logit_lens.py", "gen_scaling.py"]:
    subprocess.run([sys.executable, script], check=True)
