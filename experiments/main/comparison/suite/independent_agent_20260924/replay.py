#!/usr/bin/env python3
"""Rerun inspected agent-authored programs without network, model or PARF tools."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import time
from evaluate import ROOT, CELLS, delivered, hashes, read


def replay(cell, command, original=None, out=None):
    original = original or ROOT / "runs" / cell / "work"
    out = out or ROOT / "replays" / cell
    out.mkdir(parents=True, exist_ok=False)
    work = out / "work"
    work.mkdir()
    shutil.copytree(original / "public", work / "public")
    scripts = sorted(original.glob("*.py"))
    if not scripts:
        raise ValueError("No agent-authored program to replay")
    for script in scripts:
        shutil.copy2(script, work / script.name)
    before = hashes(work)
    cmd = ["bwrap", "--unshare-user", "--unshare-pid", "--unshare-net", "--die-with-parent",
           "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
           "--ro-bind", "/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
           "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
           "--bind", str(work), "/work", "--ro-bind", str(work / "public"), "/work/public",
           "--chdir", "/work", "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
           "--setenv", "LANG", "C.UTF-8", "--setenv", "PYTHONDONTWRITEBYTECODE", "1", *command]
    started = time.perf_counter()
    with (out / "stdout.log").open("x") as stdout, (out / "stderr.log").open("x") as stderr:
        result = subprocess.run(cmd, stdout=stdout, stderr=stderr, timeout=120)
    seconds = time.perf_counter()-started
    expected = delivered(original)
    actual = read(work / "answers.json")["predictions"] if (work / "answers.json").exists() else []
    normalize = lambda rows: sorted(rows, key=lambda r: r["id"])
    after = hashes(work)
    report = dict(command=command, seconds=seconds, returncode=result.returncode,
        model_called=False, network_namespace_disabled=True, parf_tools_mounted=False,
        labels_mounted=False, prior_answers_copied=False, program_and_public_hashes=before,
        inputs_unchanged=all(after.get(p) == h for p, h in before.items()),
        exact_predictions_and_evidence_match=normalize(expected) == normalize(actual),
        decisions_match={r["id"]:r["decision"] for r in expected} == {r["id"]:r["decision"] for r in actual})
    (out / "summary.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k != "program_and_public_hashes"}, indent=2))
    return 0 if report["returncode"] == 0 and report["inputs_unchanged"] and report["exact_predictions_and_evidence_match"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cell", required=True, choices=CELLS)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("Provide an inspected program command after --")
    raise SystemExit(replay(args.cell, command))
