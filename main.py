#!/usr/bin/env python3
"""Sandbox entrypoint: hand the bind receipt to the scorer."""
import os
import shutil

os.makedirs("/output", exist_ok=True)
src = "/bot/PREDICTED.json"
if not os.path.exists(src):  # local dry-run beside the repo files
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
shutil.copyfile(src, "/output/PREDICTED.json")
print("PREDICTED.json copied from", src)
