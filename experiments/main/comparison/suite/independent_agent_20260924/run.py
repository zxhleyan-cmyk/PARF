#!/usr/bin/env python3
"""Reuse host-side account transport, never expose that launcher to the agent."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "frontier_codeql_20260924"))
from run_frontier import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cell", required=True,
                        choices=["class_calls_s0", "package_calls_s0", "policy_exemptions_s0"])
    parser.add_argument("--codex", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.cell, ROOT / "runs" / args.cell, args.codex, independent=True))
