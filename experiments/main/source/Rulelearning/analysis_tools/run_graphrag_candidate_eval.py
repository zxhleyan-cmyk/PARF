#!/usr/bin/env python3
"""Evaluate GraphRAG candidate generation on existing Popper tasks."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Rulelearning.nshrl.evaluate import choose_best_rule  # noqa: E402
from Rulelearning.nshrl.graph_rag import GraphRAGCandidateGenerator  # noqa: E402
from Rulelearning.nshrl.prolog import load_task, rule_to_text  # noqa: E402


def default_clean9_tasks() -> List[Path]:
    root = ROOT / "Rulelearning/output/full_experiment_1/online_run/tasks"
    tasks: List[Path] = []
    for task_name in ("isAllowedToUse", "canCallClass", "overridesMethod"):
        for complexity in ("small", "mid", "xlarge"):
            task_dir = root / task_name / complexity / "clean"
            if task_dir.exists():
                tasks.append(task_dir)
    return tasks


def run_case(task_dir: Path, generator: GraphRAGCandidateGenerator, min_f1: float) -> Dict[str, object]:
    task = load_task(task_dir)
    started = time.perf_counter()
    candidates, diagnostics = generator.generate(task)
    generation_seconds = time.perf_counter() - started
    best = choose_best_rule(candidates, task.facts, task.examples) if candidates else None
    if best:
        best_rule, metrics = best
        best_rule_text = rule_to_text(best_rule)
        metrics_dict = asdict(metrics)
        best_f1 = metrics.f1
    else:
        best_rule_text = None
        metrics_dict = None
        best_f1 = 0.0
    return {
        "task_name": task.target.name,
        "target": task.target.signature,
        "task_dir": str(task_dir),
        "complexity": task_dir.parent.name,
        "noise": task_dir.name,
        "candidate_count": len(candidates),
        "best_rule": best_rule_text,
        "best_metrics": metrics_dict,
        "best_f1": best_f1,
        "accepted_f1_080": best_f1 >= 0.80,
        "accepted_f1_095": best_f1 >= 0.95,
        "accepted_min_f1": best_f1 >= min_f1,
        "generation_seconds": generation_seconds,
        "diagnostics": diagnostics,
    }


def write_report(rows: List[Dict[str, object]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "graphrag_candidate_results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    fields = [
        "task_name",
        "complexity",
        "noise",
        "candidate_count",
        "best_f1",
        "accepted_f1_080",
        "accepted_f1_095",
        "generation_seconds",
        "best_rule",
    ]
    with (output_dir / "graphrag_candidate_results.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fields})

    cases = len(rows)
    mean_f1 = sum(float(row["best_f1"]) for row in rows) / cases if cases else 0.0
    accepted_080 = sum(1 for row in rows if row["accepted_f1_080"])
    accepted_095 = sum(1 for row in rows if row["accepted_f1_095"])
    mean_candidates = sum(int(row["candidate_count"]) for row in rows) / cases if cases else 0.0
    mean_seconds = sum(float(row["generation_seconds"]) for row in rows) / cases if cases else 0.0

    lines = [
        "# GraphRAG Candidate Generation Evaluation",
        "",
        "本实验把 `bk.pl` 视为知识图谱，对正例中的目标实体对执行多跳路径检索，",
        "再将高频证据链编译为候选 Horn 规则，并用现有符号 evaluator 评分。",
        "",
        "## Aggregate",
        "",
        "| Cases | Mean candidates | Mean best F1 | F1>=0.80 | F1>=0.95 | Mean generation seconds |",
        "|---:|---:|---:|---:|---:|---:|",
        f"| {cases} | {mean_candidates:.2f} | {mean_f1:.3f} | {accepted_080}/{cases} | {accepted_095}/{cases} | {mean_seconds:.3f} |",
        "",
        "## Per Case",
        "",
        "| Task | Complexity | Noise | Candidates | Best F1 | Best rule |",
        "|---|---|---|---:|---:|---|",
    ]
    for row in rows:
        best_rule = str(row.get("best_rule") or "None").replace("|", "\\|")
        lines.append(
            f"| {row['task_name']} | {row['complexity']} | {row['noise']} | "
            f"{row['candidate_count']} | {float(row['best_f1']):.3f} | `{best_rule}` |"
        )
    lines.extend(["", "## Retrieval Diagnostics", ""])
    for row in rows:
        diag = row["diagnostics"]
        lines.append(f"### {row['task_name']} / {row['complexity']} / {row['noise']}")
        lines.append(f"- retrieved paths: `{diag.get('retrieved_path_count')}`")
        lines.append(f"- unique path signatures: `{diag.get('unique_path_signatures')}`")
        lines.append(f"- common pair constraints: `{diag.get('common_pair_constraints')}`")
        lines.append("")
    (output_dir / "graphrag_candidate_report.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", action="append", type=Path, default=[])
    parser.add_argument("--output-dir", type=Path, default=Path("Rulelearning/output/graphrag_candidate_eval/20260530_clean9"))
    parser.add_argument("--max-depth", type=int, default=5)
    parser.add_argument("--max-positive-examples", type=int, default=30)
    parser.add_argument("--max-paths-per-example", type=int, default=40)
    parser.add_argument("--max-edges-per-node", type=int, default=300)
    parser.add_argument("--max-candidates", type=int, default=60)
    parser.add_argument("--disable-pair-constraints", action="store_true")
    parser.add_argument("--traversal-strategy", choices=["bfs", "dfs"], default="bfs")
    parser.add_argument("--constraint-mode", choices=["direct", "attribute", "both", "none"], default="direct")
    parser.add_argument("--min-path-support", type=int, default=1)
    parser.add_argument("--min-f1", type=float, default=0.80)
    args = parser.parse_args()

    task_dirs = args.task_dir or default_clean9_tasks()
    generator = GraphRAGCandidateGenerator(
        max_depth=args.max_depth,
        max_positive_examples=args.max_positive_examples,
        max_paths_per_example=args.max_paths_per_example,
        max_edges_per_node=args.max_edges_per_node,
        max_candidates=args.max_candidates,
        enable_pair_constraints=not args.disable_pair_constraints,
        traversal_strategy=args.traversal_strategy,
        constraint_mode=args.constraint_mode,
        min_path_support=args.min_path_support,
    )
    rows = []
    for task_dir in task_dirs:
        row = run_case(task_dir, generator, min_f1=args.min_f1)
        rows.append(row)
        print(f"{row['task_name']} {row['complexity']}/{row['noise']}: best_f1={float(row['best_f1']):.3f}")
    write_report(rows, args.output_dir)
    print(f"Wrote {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
