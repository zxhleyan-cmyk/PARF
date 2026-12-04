#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import time

p = argparse.ArgumentParser()
p.add_argument("--output", type=Path, required=True)
p.add_argument("--cwd", type=Path, required=True)
p.add_argument("--timeout", type=int, default=300)
p.add_argument("command", nargs=argparse.REMAINDER)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=False)
cmd = a.command[1:] if a.command and a.command[0] == "--" else a.command
started = time.monotonic()
with (a.output / "stdout.log").open("x") as log:
    proc = subprocess.Popen(cmd, cwd=a.cwd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        code = proc.wait(timeout=a.timeout)
        status = "completed" if code == 0 else "failed"
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
        status, code = "timeout", proc.returncode
result = {"command": cmd, "cwd": str(a.cwd), "status": status,
          "exit_code": code, "wall_seconds": time.monotonic() - started}
(a.output / "status.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result))
raise SystemExit(0 if status == "completed" else 1)
