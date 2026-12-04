#!/usr/bin/env python3
"""Start ParsingJavaProjects.py as a detached background process."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Start Java project parsing in background.")
    parser.add_argument("--source-root", required=True)
    parser.add_argument("--log-dir", default="ParsingProject/output/background")
    parser.add_argument("--clear-database", action="store_true")
    parser.add_argument("--progress-every", default="100")
    args = parser.parse_args()

    repo = Path(__file__).resolve().parents[1]
    log_dir = repo / args.log_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = log_dir / "spring_parse.nohup.log"
    pid_path = log_dir / "spring_parse.pid"
    meta_path = log_dir / "spring_parse_start.json"

    env = os.environ.copy()
    env["PARSING_SOURCE_ROOT"] = str(Path(args.source_root).resolve())
    env["PARSING_CLEAR_DATABASE"] = "true" if args.clear_database else "false"
    env["PARSING_PROGRESS_EVERY_FILES"] = str(args.progress_every)

    command = [
        "conda",
        "run",
        "-n",
        "rule_learning",
        "python",
        "ParsingProject/ParsingJavaProjects.py",
    ]
    with stdout_path.open("ab") as stdout:
        process = subprocess.Popen(
            command,
            cwd=repo,
            env=env,
            stdout=stdout,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    pid_path.write_text(f"{process.pid}\n", encoding="utf-8")
    meta_path.write_text(
        json.dumps(
            {
                "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "pid": process.pid,
                "command": command,
                "source_root": env["PARSING_SOURCE_ROOT"],
                "clear_database": env["PARSING_CLEAR_DATABASE"],
                "stdout": str(stdout_path),
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(process.pid)


if __name__ == "__main__":
    main()
