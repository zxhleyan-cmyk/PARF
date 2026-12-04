from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

from .checks import check_tree, metrics, validate_public
from .common import SUITE, digest, file_hashes, import_core, read_json, write_json


def combine_sources(task_id: str, task_run: Path, output: Path):
    """Reuse frozen train-only discoveries, retaining source failures and costs."""
    candidates, sources = [], []
    for method in ("typed_path", "graphrag"):
        source_dir = task_run / method
        status = read_json(source_dir / "status.json")
        item = {"source": method, "status": status["run_status"],
                "discovery_wall_seconds": status.get("phase_wall_seconds", {}).get("discover")}
        library = source_dir / "frozen_rules.json"
        if library.exists():
            frozen = read_json(library)
            if frozen["task"] != task_id:
                raise ValueError("Source library belongs to a different task")
            item.update(library_sha256=digest(library), source_records=frozen["source_records"])
            candidates.extend(frozen["rules"])
        sources.append(item)
    chosen = sorted(candidates, key=lambda r: (-r["f1"], r["source_method"] != "typed_path", r["rule"]))[:1]
    write_json(output, {"task": task_id, "method": "parf_offline_two_sources", "rules": chosen,
                       "source_records": sources, "complete_parf": False, "agent_executed": False,
                       "discovery_seconds": sum(r["discovery_wall_seconds"] or 0 for r in sources),
                       "selection": "Reuse source discoveries; highest training F1; tie typed_path then lexical rule",
                       "budget_note": "Cumulative source discovery wall time, including timeouts; not a new independent discovery run or full PARF"})


def score(dataset: Path, public: Path, predictions: dict, rules: list[str]):
    spec = read_json(public / "task.json")
    validate_public(public, read_json(dataset / "private" / (spec["id"] + ".public_hashes.json")))
    labels = read_json(dataset / "private" / (spec["id"] + ".labels.json"))
    queries = {row["id"]: row for row in read_json(public / "queries.json")}
    rows = predictions["rows"]
    if len(rows) != len({row["id"] for row in rows}):
        raise ValueError("Duplicate prediction ID")
    result = metrics({row["id"]: row["positive"] for row in labels}, {row["id"]: row["decision"] for row in rows})
    valid, invalid, missing = 0, [], []
    facts = read_json(public / "facts.json")
    for row in rows:
        if row["decision"] != "SUPPORTED":
            continue
        if not row.get("proof"):
            missing.append(row["id"])
            continue
        query = spec["target"] + "(" + ",".join(queries[row["id"]]["args"]) + ")"
        try:
            check_tree(row["proof"], query, rules, facts)
            valid += 1
        except (ValueError, KeyError, TypeError) as exc:
            invalid.append({"id": row["id"], "error": str(exc)})
    result.update({"valid_proof_count": valid, "invalid_proofs": invalid, "missing_proof_ids": missing,
                   "research_ready": False, "scope": "explicit-import projection; independent human/native checks pending"})
    return result


def run_offline(dataset: Path, output: Path):
    output.mkdir(parents=True, exist_ok=False)
    core = import_core()
    code_hashes = file_hashes(core / "nshrl")
    code_hashes = {k: v for k, v in code_hashes.items() if k.endswith(".py")}
    config = read_json(dataset / "protocol.json")
    write_json(output / "environment.json", {"python": platform.python_version(), "platform": platform.platform(),
               "core_hashes": code_hashes, "protocol_sha256": digest(dataset / "protocol.json"),
               "dataset_hashes": file_hashes(dataset), "harness_hashes": file_hashes(SUITE / "src")})
    statuses, summaries = [], []
    for preparation in read_json(dataset / "preparation_status.json"):
        if preparation["status"] != "ready_for_offline_validation":
            statuses.append({**preparation, "run_status": "skipped_not_ready"})
            continue
        task_id = preparation["task"]
        public = dataset / "public" / task_id
        for method in ("typed_path", "graphrag", "parf_offline_two_sources"):
            run = output / task_id / method
            run.mkdir(parents=True)
            frozen, predictions = run / "frozen_rules.json", run / "predictions.json"
            status = {"task": task_id, "method": method, "run_status": "completed", "research_ready": False,
                      "phase_wall_seconds": {}}
            commands = [
                [sys.executable, "-B", str(SUITE / "scripts/run_experiment.py"), "discover", "--public", str(public), "--method", method, "--output", str(frozen)],
                [sys.executable, "-B", str(SUITE / "scripts/run_experiment.py"), "predict", "--public", str(public), "--frozen", str(frozen), "--output", str(predictions)],
            ]
            phases = ["discover", "predict"]
            if method == "parf_offline_two_sources":
                combine_sources(task_id, output / task_id, frozen)
                status["discovery_mode"] = "reuse_frozen_sources"
                phases, commands = ["predict"], commands[1:]
            for phase, cmd in zip(phases, commands):
                print(f"{task_id} {method} {phase}", flush=True)
                started = time.perf_counter()
                try:
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=config["worker_timeout_seconds"])
                    (run / (phase + ".log")).write_text(proc.stdout + proc.stderr, encoding="utf-8")
                    if proc.returncode:
                        status.update(run_status="failed", phase=phase, returncode=proc.returncode)
                        break
                except subprocess.TimeoutExpired as exc:
                    def as_text(value):
                        return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else (value or "")
                    (run / (phase + ".log")).write_text(as_text(exc.stdout) + as_text(exc.stderr) + "\nTIMEOUT\n", encoding="utf-8")
                    status.update(run_status="timeout", phase=phase)
                    break
                finally:
                    status["phase_wall_seconds"][phase] = time.perf_counter() - started
            if status["run_status"] == "completed":
                library = read_json(frozen)
                result = score(dataset, public, read_json(predictions), [r["rule"] for r in library["rules"]])
                result.update(task=task_id, method=method, accepted_rules=len(library["rules"]), discovery_seconds=library["discovery_seconds"])
                write_json(run / "evaluation.json", result)
                summaries.append(result)
            write_json(run / "status.json", status)
            statuses.append(status)
    write_json(output / "run_status.json", statuses)
    write_json(output / "summary.json", summaries)
    columns = ["task", "method", "accepted_rules", "tp", "fp", "fn", "tn", "precision", "recall", "positive_abstention", "valid_proof_count", "discovery_seconds", "research_ready"]
    with (output / "summary.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(summaries)
    write_json(output / "pending_methods.json", {
        "full_parf_with_strategy_agent": "pending real agent input, matched budgets, and model configuration",
        "frontier_tool_agent": "pending actual model/version/budget and isolated execution",
        "native_architecture_tool": "pending project build, exact exceptions, and native checker run",
        "manual_source_and_policy_adjudication": "pending; no final architectural violation claims",
    })
    return statuses


def export_agent(dataset: Path, task_id: str, output: Path):
    public = dataset / "public" / task_id
    if not public.resolve().is_relative_to((dataset / "public").resolve()):
        raise ValueError("Invalid task ID")
    hashes = validate_public(public, read_json(dataset / "private" / (task_id + ".public_hashes.json")))
    if output.resolve().is_relative_to(dataset.resolve()):
        raise ValueError("Export outside dataset to avoid exposing evaluator files")
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(public, output / "task")
    write_json(output / "input_manifest.json", {"task_id": task_id, "files": hashes, "contains_test_labels": False,
               "sandbox_status": "EXPORT_ONLY_NOT_A_SANDBOX", "required_execution": "Mount only this directory into a fresh sandbox; never mount the host workspace"})
    (output / "TASK.md").write_text(
        "# Architecture relation task\n\nRead task/task.json for the exact restricted semantics. "
        "Use facts, entity names, source evidence and training examples to propose rules or answer "
        "the unlabeled queries. You may validate on training examples and abstain. Do not access "
        "external answer files. Save every tool/model interaction. Report model snapshot, tool "
        "version, time, token use, and any failures. The task is an import-projection pilot, not "
        "a complete program-semantics or architecture-compliance verdict.\n", encoding="utf-8")


def import_agent(dataset: Path, task_id: str, result_file: Path, output: Path):
    """Score a real recorded run without treating missing evidence as success."""
    if not (dataset / "public" / task_id).resolve().is_relative_to((dataset / "public").resolve()):
        raise ValueError("Invalid task ID")
    result = read_json(result_file)
    required = {"model", "agent_version", "wall_seconds", "input_tokens", "output_tokens", "trace_file", "trace_sha256", "task_id", "input_hashes", "execution_kind"}
    metadata = result.get("metadata", {})
    if required - set(metadata) or metadata.get("execution_kind") != "real_model_run" or metadata.get("task_id") != task_id:
        raise ValueError("Require actual run metadata, not a fixture or synthetic agent result")
    trace = (result_file.parent / metadata["trace_file"]).resolve()
    if not trace.is_relative_to(result_file.parent.resolve()) or not trace.is_file() or trace.stat().st_size == 0 or digest(trace) != metadata["trace_sha256"]:
        raise ValueError("Missing or mismatched execution trace")
    public = dataset / "public" / task_id
    validate_public(public, metadata["input_hashes"])
    evaluated = score(dataset, public, result, result.get("rules", []))
    evaluated.update(metadata=metadata, verification_note="Trace presence/hash checked, authors must inspect authenticity and sandbox isolation; rule admission provenance not independently attested")
    write_json(output, evaluated)


def main():
    parser = argparse.ArgumentParser(description="Isolated unified rebuttal experiment")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--config", type=Path, default=SUITE / "configs/pilot.json")
    p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("run-offline")
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("discover")
    p.add_argument("--public", type=Path, required=True)
    p.add_argument("--method", choices=["typed_path", "graphrag", "parf_offline_two_sources"], required=True)
    p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("predict")
    p.add_argument("--public", type=Path, required=True)
    p.add_argument("--frozen", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    for command in ("export-agent", "import-agent"):
        p = sub.add_parser(command)
        p.add_argument("--dataset", type=Path, required=True)
        p.add_argument("--task-id", required=True)
        p.add_argument("--output", type=Path, required=True)
        if command == "import-agent":
            p.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        from .prepare import prepare
        print(json.dumps(prepare(args.config.resolve(), args.output.resolve()), indent=2))
    elif args.command == "run-offline":
        statuses = run_offline(args.dataset.resolve(), args.output.resolve())
        if any(row["run_status"] in {"failed", "timeout"} for row in statuses):
            raise SystemExit(1)
    elif args.command == "discover":
        from .core import discover
        discover(args.public, args.output, args.method)
    elif args.command == "predict":
        from .core import predict
        predict(args.public, args.frozen, args.output)
    elif args.command == "export-agent":
        export_agent(args.dataset, args.task_id, args.output)
    else:
        import_agent(args.dataset, args.task_id, args.result, args.output)
