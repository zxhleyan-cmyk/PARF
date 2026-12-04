#!/usr/bin/env python3
"""Run Agent‑Symbolic Hybrid Rule Learning (AS-HRL) end-to-end with GraphRAG as the guide provider."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[2]


def default_teammates_clean9() -> List[Path]:
    root = ROOT / "Rulelearning/output/full_experiment_1/online_run/tasks"
    return [
        root / task / complexity / "clean"
        for task in ("isAllowedToUse", "canCallClass", "overridesMethod")
        for complexity in ("small", "mid", "xlarge")
    ]


def default_spring_smoke() -> List[Path]:
    root = ROOT / "Rulelearning/output/experiments/20260517_160509__spring_framework__primary_xlarge_max__popper__qwen35_27b/tasks"
    return [
        root / "canCallClass" / "xlarge" / "clean",
        root / "overridesMethod" / "xlarge" / "clean",
    ]


def run_case(task_dir: Path, output_dir: Path, args: argparse.Namespace) -> Dict[str, object]:
    cmd = [
        sys.executable,
        "-m",
        "Rulelearning.nshrl.cli",
        "learn",
        "--task-dir",
        str(task_dir),
        "--output-dir",
        str(output_dir),
        "--guide-provider",
        "graphrag",
        "--predicate-budget",
        str(args.predicate_budget),
        "--rounds",
        "1",
        "--candidate-first",
        "--strict-candidate-first",
        "--min-f1",
        str(args.min_f1),
        "--bk-slice-examples",
        "--bk-slice-depth",
        str(args.bk_slice_depth),
        "--graphrag-max-depth",
        str(args.graphrag_max_depth),
        "--graphrag-max-positive-examples",
        str(args.graphrag_max_positive_examples),
        "--graphrag-max-paths-per-example",
        str(args.graphrag_max_paths_per_example),
        "--graphrag-max-edges-per-node",
        str(args.graphrag_max_edges_per_node),
        "--graphrag-max-candidates",
        str(args.graphrag_max_candidates),
        "--graphrag-traversal-strategy",
        args.graphrag_traversal_strategy,
        "--graphrag-constraint-mode",
        args.graphrag_constraint_mode,
        "--graphrag-min-path-support",
        str(args.graphrag_min_path_support),
        "--json",
    ]
    if args.graphrag_disable_pair_constraints:
        cmd.insert(-1, "--graphrag-disable-pair-constraints")
    started = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=args.case_timeout)
    elapsed = time.perf_counter() - started
    summary_path = output_dir / "summary.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    else:
        summary = {"status": "runner_failed", "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]}
    summary["case_elapsed_seconds"] = elapsed
    summary["task_dir"] = str(task_dir)
    summary["case_output_dir"] = str(output_dir)
    summary["returncode"] = proc.returncode
    if proc.stderr:
        (output_dir / "runner.stderr.log").write_text(proc.stderr, encoding="utf-8")
    if proc.stdout:
        (output_dir / "runner.stdout.log").write_text(proc.stdout, encoding="utf-8")
    return summary


def write_report(rows: List[Dict[str, object]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "combined_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    cases = len(rows)
    ok = sum(1 for row in rows if row.get("status") == "ok")
    rejected = sum(1 for row in rows if row.get("status") == "candidate_rejected")
    weak = sum(1 for row in rows if row.get("status") == "weak")
    f1s = [float((row.get("metrics") or {}).get("f1", 0.0)) for row in rows]
    mean_f1 = sum(f1s) / cases if cases else 0.0
    f1_080 = sum(1 for f1 in f1s if f1 >= 0.80)
    f1_095 = sum(1 for f1 in f1s if f1 >= 0.95)
    mean_time = sum(float(row.get("case_elapsed_seconds", 0.0)) for row in rows) / cases if cases else 0.0
    lines = [
        "# AS-HRL GraphRAG End-to-End Report",
        "",
        "| Cases | OK | Weak | Rejected | Mean F1 | F1>=0.80 | F1>=0.95 | Mean wall time(s) |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
        f"| {cases} | {ok} | {weak} | {rejected} | {mean_f1:.3f} | {f1_080}/{cases} | {f1_095}/{cases} | {mean_time:.2f} |",
        "",
        "## Per Case",
        "",
        "| Task | Complexity | Status | F1 | Final rule |",
        "|---|---|---|---:|---|",
    ]
    for row in rows:
        task_dir = Path(str(row.get("task_dir", "")))
        task = row.get("target", "").split("/", 1)[0] if row.get("target") else task_dir.parents[1].name
        complexity = task_dir.parent.name
        metrics = row.get("metrics") or {}
        rule = str(row.get("final_rule") or row.get("best_candidate_rule") or "None").replace("|", "\\|")
        lines.append(f"| {task} | {complexity} | {row.get('status')} | {float(metrics.get('f1', 0.0)):.3f} | `{rule}` |")
    (output_dir / "end2end_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=["teammates_clean9", "spring_smoke"], default="teammates_clean9")
    parser.add_argument("--task-dir", action="append", type=Path, default=[])
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--predicate-budget", type=int, default=12)
    parser.add_argument("--min-f1", type=float, default=0.8)
    parser.add_argument("--bk-slice-depth", type=int, default=1)
    parser.add_argument("--graphrag-max-depth", type=int, default=5)
    parser.add_argument("--graphrag-max-positive-examples", type=int, default=8)
    parser.add_argument("--graphrag-max-paths-per-example", type=int, default=12)
    parser.add_argument("--graphrag-max-edges-per-node", type=int, default=80)
    parser.add_argument("--graphrag-max-candidates", type=int, default=30)
    parser.add_argument("--graphrag-disable-pair-constraints", action="store_true")
    parser.add_argument("--graphrag-traversal-strategy", choices=["bfs", "dfs"], default="bfs")
    parser.add_argument("--graphrag-constraint-mode", choices=["direct", "attribute", "both", "none"], default="direct")
    parser.add_argument("--graphrag-min-path-support", type=int, default=1)
    parser.add_argument("--case-timeout", type=int, default=900)
    args = parser.parse_args()

    if args.task_dir:
        task_dirs = args.task_dir
    elif args.suite == "spring_smoke":
        task_dirs = default_spring_smoke()
    else:
        task_dirs = default_teammates_clean9()

    rows = []
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for task_dir in task_dirs:
        case_id = "__".join(task_dir.parts[-3:])
        case_out = args.output_dir / "runs" / case_id
        case_out.mkdir(parents=True, exist_ok=True)
        row = run_case(task_dir, case_out, args)
        rows.append(row)
        metrics = row.get("metrics") or {}
        print(f"{case_id}: {row.get('status')} f1={float(metrics.get('f1', 0.0)):.3f}")
    write_report(rows, args.output_dir)
    print(f"Wrote {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
