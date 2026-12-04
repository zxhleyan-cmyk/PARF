#!/usr/bin/env python3
"""Independently build CodeQL databases; never read learner labels or fact files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parent
SUITE = ROOT.parent


def save(path, value):
    with path.open("x") as f:
        json.dump(value, f, indent=2)
        f.write("\n")


def hashes(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def logged(cmd, cwd, out, timeout=1200):
    out.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    with (out / "stdout.log").open("x") as stdout, (out / "stderr.log").open("x") as stderr:
        p = subprocess.Popen(list(map(str, cmd)), cwd=cwd, stdout=stdout, stderr=stderr,
                             start_new_session=True)
        timed_out = False
        try:
            code = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(p.pid, signal.SIGTERM)
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
            code = p.returncode
    record = dict(command=list(map(str, cmd)), returncode=code, timed_out=timed_out,
                  seconds=time.perf_counter()-start)
    save(out / "status.json", record)
    if code:
        raise RuntimeError(f"Command failed; logs preserved at {out}")
    return record


def build(args):
    args.output.mkdir(parents=True, exist_ok=False)
    source = (SUITE / "rule_discovery/data/v1/project" if args.variant == "base" else
              SUITE / "single_task_checkstyle/build/mutated")
    project = args.storage / (args.variant + "_project")
    database = args.storage / (args.variant + "_database")
    shutil.copytree(source, project, ignore=shutil.ignore_patterns("target", "__pycache__", "*.pyc"))
    save(args.output / "source_hashes.json", hashes(project / "src"))
    shutil.copy2(project / "pom.xml", args.output / "pom.xml")
    version = json.loads(subprocess.check_output([str(args.codeql), "version", "--format=json"]))
    save(args.output / "version.json", version)
    cmd = [args.codeql, "database", "create", database, "--language=java", "--source-root", project,
           "--command=mvn -o -B -ntp -DskipTests compile", "--threads=2", "--ram=4096"]
    status = logged(cmd, project, args.output / "build")
    save(args.output / "manifest.json", dict(variant=args.variant, database=str(database),
         source=str(source), build=status, labels_loaded=False,
         source_unchanged=hashes(source / "src") == hashes(project / "src"),
         scope="Main Checkstyle Java sources + generated ANTLR sources; reduced Maven lifecycle"))
    print(json.dumps(status, indent=2))


def query(args):
    args.output.mkdir(parents=True, exist_ok=False)
    frozen = args.output / "queries"
    shutil.copytree(ROOT / "queries", frozen)
    save(args.output / "query_hashes.json", hashes(frozen))
    for name in args.names:
        q = frozen / (name + ".ql")
        status = logged([args.codeql, "query", "run", q, "--database", args.database,
                         "--output", args.output / (name + ".bqrs"), "--threads=2", "--ram=4096"],
                        frozen, args.output / (name + "_run"))
        logged([args.codeql, "bqrs", "decode", args.output / (name + ".bqrs"),
                "--format=json", "--output", args.output / (name + ".json")],
               frozen, args.output / (name + "_decode"))
        print(name, status["seconds"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--codeql", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    sub = p.add_subparsers(dest="action", required=True)
    b = sub.add_parser("build")
    b.add_argument("--variant", choices=["base", "mutated"], required=True)
    b.add_argument("--storage", type=Path, required=True)
    q = sub.add_parser("query")
    q.add_argument("--database", type=Path, required=True)
    q.add_argument("--names", nargs="+", required=True)
    a = p.parse_args()
    a.output = a.output.resolve()
    (build if a.action == "build" else query)(a)
