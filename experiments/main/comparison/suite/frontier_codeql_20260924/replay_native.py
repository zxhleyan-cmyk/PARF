#!/usr/bin/env python3
"""Replay a delivered agent rule with no model calls, in a fresh process."""
import argparse
from pathlib import Path
import sys

p = argparse.ArgumentParser()
p.add_argument("--work", type=Path, required=True)
p.add_argument("--library", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
sys.path.insert(0, str(a.work.resolve()))
from native_tools import predict
value = predict(a.library.resolve(), a.output.resolve())
print("Replayed", len(value["rows"]), "queries without model calls")
