"""Run Typed-path, GraphRAG and Strategy Agent, then evaluate the selected rule."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from run_offline import ROOT, evaluate, prepare, read, save

sys.path.insert(0, str(ROOT / "suite/rule_discovery"))
from selection import select_verified


def command(args, cwd, directory, timeout):
    directory.mkdir(parents=True)
    start = time.perf_counter()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(cwd))
    with (directory / "stdout.log").open("w") as out, (directory / "stderr.log").open("w") as err:
        result = subprocess.run(args, cwd=cwd, env=env, stdout=out, stderr=err, timeout=timeout)
    save(directory / "status.json", dict(command=args, returncode=result.returncode,
         seconds=time.perf_counter() - start))
    result.check_returncode()


def learning_command(work, destination, provider, endpoint, model):
    spec = read(work / "public/task.json")
    args = [sys.executable, "-B", "-m", "nshrl.cli", "learn",
            "--task-dir", str(work / "train"), "--output-dir", str(destination / "learn"),
            "--guide-provider", provider, "--objective", spec["policy"], "--min-f1", "1.0",
            "--predicate-budget", str(len(spec["schema"])), "--rounds", "1", "--timeout", "180",
            "--candidate-first", "--strict-candidate-first",
            "--graphrag-max-depth", str(spec["max_body"]),
            "--graphrag-max-positive-examples", "30", "--graphrag-max-paths-per-example", "40",
            "--graphrag-max-edges-per-node", "300", "--graphrag-max-candidates", "60",
            "--graphrag-constraint-mode", "both", "--json"]
    if provider == "agent":
        args += ["--llm-base-url", endpoint, "--llm-model", model, "--llm-timeout", "600",
                 "--agent-iterations", "3", "--agent-acceptance-f1", "1.0",
                 "--agent-paper-strict", "--agent-indexed-plan-only", "--agent-compact-actions",
                 "--agent-disable-symbolic-prior", "--agent-schema-profile-mode", "raw",
                 "--agent-portfolio-size", "1", "--agent-witness-evidence-mode", "full",
                 "--agent-max-path-queries", "5"]
    return args


def run_cell(cell, output, endpoint, model):
    output.mkdir(parents=True, exist_ok=False)
    work = output / "work"
    prepare(cell, work)
    records = []
    started = time.perf_counter()
    for name, provider in (("typed_heuristic", "heuristic"), ("graphrag", "graphrag"),
                           ("proof_strategy", "agent")):
        destination = output / "sources" / name
        source_start = time.perf_counter()
        command(learning_command(work, destination, provider, endpoint, model),
                work / "code", destination / "commands/learn", 900)
        native = read(destination / "learn/summary.json")
        state = {"ok": "admitted", "candidate_rejected": "candidate_rejected",
                 "guidance_failed": "proposal_failed"}.get(native.get("status"), "native_failure")
        library_hash = None
        if state == "admitted":
            command([sys.executable, "-B", "-m", "nshrl.cli", "export-rule-library",
                     "--summary", str(destination / "learn/summary.json"),
                     "--output", str(destination / "library.json"), "--min-f1", "1.0", "--json"],
                    work / "code", destination / "commands/export", 60)
            import hashlib
            library_hash = hashlib.sha256((destination / "library.json").read_bytes()).hexdigest()
        record = dict(source=name, status=state,
                      train_metrics=native.get("metrics") or native.get("best_candidate_metrics"),
                      rule=native.get("final_rule") or native.get("best_candidate_rule"),
                      library_sha256=library_hash)
        save(destination / "record.json", dict(record, seconds=time.perf_counter() - source_start))
        records.append(record)
    selected = select_verified(records, 1.0)
    save(output / "selection.json", selected)
    if selected["status"] == "incomplete_sources":
        raise RuntimeError("No selected rule; inspect source records")
    library = work / "selected_library.json"
    if selected["selected_source"]:
        shutil.copy2(output / "sources" / selected["selected_source"] / "library.json", library)
    else:
        save(library, {"rules": []})
    spec = importlib.util.spec_from_file_location("native_tools", work / "native_tools.py")
    native_tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native_tools)
    native_tools.predict(library, work / "predictions.json")
    result = evaluate(cell, work)
    result.update(cell=cell.name, selection=selected, sources=records,
                  seconds=time.perf_counter() - started)
    save(output / "summary.json", result)
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--endpoint", default="http://127.0.0.1:18842")
    parser.add_argument("--model", default="qwen3-8b-local")
    parser.add_argument("--cell", choices=["policy_v1_s0", "policy_v2_s0", "cross_source_s0"])
    args = parser.parse_args()
    output = args.output.resolve()
    if args.cell:
        run_cell(ROOT / "data/policy_v1/cells" / args.cell, output, args.endpoint, args.model)
        return
    output.mkdir(parents=True, exist_ok=False)
    cells = ["policy_v1_s0", "policy_v2_s0", "cross_source_s0"]
    for cell in cells:
        subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()),
                        "--output", str(output / cell), "--endpoint", args.endpoint,
                        "--model", args.model, "--cell", cell], check=True)
    save(output / "summary.json", {"cells": [read(output / cell / "summary.json") for cell in cells]})


if __name__ == "__main__":
    main()
