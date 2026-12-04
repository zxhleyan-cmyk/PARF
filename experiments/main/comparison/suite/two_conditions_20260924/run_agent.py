#!/usr/bin/env python3
"""Given-rule independent agent; only transport is shared with prior experiments."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "frontier_codeql_20260924"))
from run_frontier import run

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cell", required=True, choices=["class_calls_s0", "package_calls_s0", "policy_exemptions_s0"])
    p.add_argument("--codex", type=Path, required=True)
    a = p.parse_args()
    raise SystemExit(run(a.cell, ROOT / "given/agent" / a.cell, a.codex, independent=True,
                         given_rule=ROOT / "rules" / (a.cell + ".txt")))
