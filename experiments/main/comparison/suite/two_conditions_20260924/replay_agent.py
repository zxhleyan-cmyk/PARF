#!/usr/bin/env python3
"""Replay given-rule agent's inspected implementation, without the model."""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent / "independent_agent_20260924"))
from replay import replay
from evaluate import CELLS

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--cell",required=True,choices=CELLS)
    p.add_argument("command",nargs=argparse.REMAINDER)
    a=p.parse_args()
    cmd=a.command[1:] if a.command[:1]==["--"] else a.command
    if not cmd:p.error("Program command required")
    raise SystemExit(replay(a.cell,cmd,original=ROOT / "given/agent" / a.cell / "work",
                          out=ROOT / "replays" / a.cell))
