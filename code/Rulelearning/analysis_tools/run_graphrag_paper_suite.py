#!/usr/bin/env python3
"""Run paper-level GraphRAG candidate experiments.

This runner is intentionally separate from the older DTE experiment matrix.
It focuses on the parts of the paper that should now use graph-derived
candidates:

* GraphRAG candidate-quality evaluation.
* Strict candidate-first Agent‑Symbolic Hybrid Rule Learning (AS-HRL) end-to-end evaluation.
* Small ablations around constraints, traversal, and path-support pruning.

The script writes JSON and Markdown summaries that can be merged into the
paper experiment overview.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Rulelearning.nshrl.evaluate import choose_best_rule  # noqa: E402
from Rulelearning.nshrl.graph_rag import GraphRAGCandidateGenerator  # noqa: E402
from Rulelearning.nshrl.prolog import load_task, rule_to_text  # noqa: E402


TEAMMATES_TASK_ROOT = ROOT / "Rulelearning/output/full_experiment_1/online_run/tasks"
SPRING_TASK_ROOT = (
    ROOT
    / "Rulelearning/output/experiments/20260517_160509__spring_framework__primary_xlarge_max__popper__qwen35_27b/tasks"
)

TASKS = ("isAllowedToUse", "canCallClass", "overridesMethod")
COMPLEXITIES = ("small", "mid", "large", "xlarge", "full")
SPRING_COMPLEXITIES = ("small", "mid", "large", "xlarge")
NOISES = ("clean", "label_flip_10", "missing_bk_20", "irrelevant_bk_30")


VARIANTS = {
    "main_attr_support2": {
        "constraint_mode": "attribute",
        "min_path_support": 2,
        "traversal_strategy": "bfs",
        "enable_pair_constraints": True,
    },
    # 仅放宽路径支持度阈值，用于单独量化 support pruning 的贡献。
    # 其它配置与论文主路径保持一致，避免一次改变多个因素。
    "attr_support1": {
        "constraint_mode": "attribute",
        "min_path_support": 1,
        "traversal_strategy": "bfs",
        "enable_pair_constraints": True,
    },
    "direct_pair": {
        "constraint_mode": "direct",
        "min_path_support": 1,
        "traversal_strategy": "bfs",
        "enable_pair_constraints": True,
    },
    "no_constraints": {
        "constraint_mode": "none",
        "min_path_support": 1,
        "traversal_strategy": "bfs",
        "enable_pair_constraints": False,
    },
    "dfs_attr": {
        "constraint_mode": "attribute",
        "min_path_support": 2,
        "traversal_strategy": "dfs",
        "enable_pair_constraints": True,
    },
}


def collect_tasks(
    project: str,
    matrix: str,
    complexities: Sequence[str] | None = None,
    noises: Sequence[str] | None = None,
) -> List[Path]:
    root = TEAMMATES_TASK_ROOT if project == "teammates" else SPRING_TASK_ROOT
    default_complexities = COMPLEXITIES if project == "teammates" else SPRING_COMPLEXITIES
    selected_complexities = tuple(complexities or default_complexities)
    selected_noises = tuple(noises or NOISES)
    if matrix == "clean9":
        selected_complexities = ("small", "mid", "xlarge")
        selected_noises = ("clean",)
    elif matrix == "clean_all_complexities":
        selected_noises = ("clean",)
    elif matrix == "xlarge_clean":
        selected_complexities = ("xlarge",)
        selected_noises = ("clean",)
    elif matrix == "full":
        pass
    else:
        raise ValueError(f"unsupported matrix: {matrix}")

    output: List[Path] = []
    for task_name in TASKS:
        for complexity in selected_complexities:
            for noise in selected_noises:
                task_dir = root / task_name / complexity / noise
                if task_dir.exists():
                    output.append(task_dir)
    return output


def infer_case(task_dir: Path) -> Dict[str, str]:
    return {
        "task_name": task_dir.parents[1].name,
        "complexity": task_dir.parent.name,
        "noise": task_dir.name,
        "case_id": "__".join(task_dir.parts[-3:]),
    }


def make_generator(config: Dict[str, object], args: argparse.Namespace) -> GraphRAGCandidateGenerator:
    return GraphRAGCandidateGenerator(
        max_depth=args.max_depth,
        max_positive_examples=args.max_positive_examples,
        max_paths_per_example=args.max_paths_per_example,
        max_edges_per_node=args.max_edges_per_node,
        max_candidates=args.max_candidates,
        enable_pair_constraints=bool(config["enable_pair_constraints"]),
        traversal_strategy=str(config["traversal_strategy"]),
        constraint_mode=str(config["constraint_mode"]),
        min_path_support=int(config["min_path_support"]),
    )


def run_candidate_case(task_dir: Path, generator: GraphRAGCandidateGenerator, min_f1: float) -> Dict[str, object]:
    task = load_task(task_dir)
    started = time.perf_counter()
    candidates, diagnostics = generator.generate(task)
    generation_seconds = time.perf_counter() - started
    best = choose_best_rule(candidates, task.facts, task.examples) if candidates else None
    if best:
        rule, metrics = best
        best_rule = rule_to_text(rule)
        metrics_dict = asdict(metrics)
        f1 = metrics.f1
    else:
        best_rule = None
        metrics_dict = None
        f1 = 0.0
    return {
        **infer_case(task_dir),
        "target": task.target.signature,
        "task_dir": str(task_dir),
        "candidate_count": len(candidates),
        "best_rule": best_rule,
        "best_metrics": metrics_dict,
        "best_f1": f1,
        "accepted_f1_080": f1 >= 0.80,
        "accepted_f1_095": f1 >= 0.95,
        "accepted_min_f1": f1 >= min_f1,
        "generation_seconds": generation_seconds,
        "diagnostics": diagnostics,
    }


def run_end2end_case(task_dir: Path, output_dir: Path, variant_config: Dict[str, object], args: argparse.Namespace) -> Dict[str, object]:
    runner_summary_path = output_dir / "runner_summary.json"
    if args.resume and runner_summary_path.exists():
        summary = json.loads(runner_summary_path.read_text(encoding="utf-8"))
        summary["resumed_existing"] = True
        return summary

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
        str(args.max_depth),
        "--graphrag-max-positive-examples",
        str(args.max_positive_examples),
        "--graphrag-max-paths-per-example",
        str(args.max_paths_per_example),
        "--graphrag-max-edges-per-node",
        str(args.max_edges_per_node),
        "--graphrag-max-candidates",
        str(args.max_candidates),
        "--graphrag-traversal-strategy",
        str(variant_config["traversal_strategy"]),
        "--graphrag-constraint-mode",
        str(variant_config["constraint_mode"]),
        "--graphrag-min-path-support",
        str(variant_config["min_path_support"]),
        "--json",
    ]
    if not bool(variant_config["enable_pair_constraints"]):
        cmd.insert(-1, "--graphrag-disable-pair-constraints")

    started = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=args.case_timeout,
        )
        elapsed = time.perf_counter() - started
        summary_path = output_dir / "summary.json"
        if summary_path.exists():
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        else:
            summary = {"status": "runner_failed", "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]}
        summary["returncode"] = proc.returncode
    except subprocess.TimeoutExpired as exc:
        elapsed = time.perf_counter() - started
        summary = {
            "status": "timeout",
            "returncode": None,
            "stdout": (exc.stdout or "")[-2000:] if isinstance(exc.stdout, str) else "",
            "stderr": (exc.stderr or "")[-2000:] if isinstance(exc.stderr, str) else "",
        }
    summary.update(infer_case(task_dir))
    summary["task_dir"] = str(task_dir)
    summary["case_output_dir"] = str(output_dir)
    summary["case_elapsed_seconds"] = elapsed
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "runner_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def aggregate_rows(rows: Sequence[Dict[str, object]], f1_key: str) -> Dict[str, object]:
    cases = len(rows)
    f1s = [float(row.get(f1_key) or ((row.get("metrics") or {}).get("f1", 0.0))) for row in rows]
    statuses: Dict[str, int] = {}
    for row in rows:
        status = str(row.get("status", "candidate_scored"))
        statuses[status] = statuses.get(status, 0) + 1
    return {
        "cases": cases,
        "mean_f1": sum(f1s) / cases if cases else 0.0,
        "f1_ge_080": sum(f1 >= 0.80 for f1 in f1s),
        "f1_ge_095": sum(f1 >= 0.95 for f1 in f1s),
        "mean_seconds": (
            sum(float(row.get("case_elapsed_seconds", row.get("generation_seconds", 0.0)) or 0.0) for row in rows) / cases
            if cases
            else 0.0
        ),
        "statuses": statuses,
    }


def write_variant_report(
    mode: str,
    project: str,
    matrix: str,
    variant: str,
    rows: Sequence[Dict[str, object]],
    out_dir: Path,
) -> None:
    f1_key = "best_f1" if mode == "candidate" else "metrics"
    agg = aggregate_rows(rows, "best_f1" if mode == "candidate" else "")
    (out_dir / f"{mode}_results.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / f"{mode}_aggregate.json").write_text(json.dumps(agg, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        f"# GraphRAG {mode} Report",
        "",
        f"- Project: `{project}`",
        f"- Matrix: `{matrix}`",
        f"- Variant: `{variant}`",
        "",
        "| Cases | Mean F1 | F1>=0.80 | F1>=0.95 | Mean seconds | Statuses |",
        "|---:|---:|---:|---:|---:|---|",
        (
            f"| {agg['cases']} | {agg['mean_f1']:.3f} | {agg['f1_ge_080']}/{agg['cases']} | "
            f"{agg['f1_ge_095']}/{agg['cases']} | {agg['mean_seconds']:.2f} | `{agg['statuses']}` |"
        ),
        "",
        "| Task | Complexity | Noise | Status | F1 | Rule |",
        "|---|---|---|---|---:|---|",
    ]
    for row in rows:
        if mode == "candidate":
            f1 = float(row.get("best_f1", 0.0))
            status = "candidate_scored"
            rule = str(row.get("best_rule") or "None")
        else:
            metrics = row.get("metrics") or {}
            f1 = float(metrics.get("f1", 0.0))
            status = str(row.get("status"))
            rule = str(row.get("final_rule") or row.get("best_candidate_rule") or "None")
        rule = rule.replace("|", "\\|")
        lines.append(
            f"| {row.get('task_name')} | {row.get('complexity')} | {row.get('noise')} | "
            f"{status} | {f1:.3f} | `{rule}` |"
        )
    (out_dir / f"{mode}_report.md").write_text("\n".join(lines), encoding="utf-8")


def write_suite_report(output_dir: Path, run_records: Sequence[Dict[str, object]]) -> None:
    # 同一个输出根目录会分多次补跑不同矩阵。每次写总报告前重新扫描
    # 已有聚合文件，避免最后一次局部运行覆盖掉先前实验的顶层索引。
    merged_records = discover_suite_records(output_dir, run_records)
    lines = [
        "# GraphRAG Paper Experiment Suite",
        "",
        f"Output root: `{output_dir}`",
        "",
        "| Mode | Project | Matrix | Variant | Cases | Mean F1 | F1>=0.80 | F1>=0.95 | Mean seconds | Output |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for record in merged_records:
        agg = record["aggregate"]
        lines.append(
            f"| {record['mode']} | {record['project']} | {record['matrix']} | {record['variant']} | "
            f"{agg['cases']} | {agg['mean_f1']:.3f} | {agg['f1_ge_080']}/{agg['cases']} | "
            f"{agg['f1_ge_095']}/{agg['cases']} | {agg['mean_seconds']:.2f} | `{record['output_dir']}` |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- `main_attr_support2` is the recommended GraphRAG configuration for the paper: attribute equality constraints plus support pruning.",
            "- `attr_support1` isolates the contribution of support pruning while preserving BFS and attribute constraints.",
            "- `direct_pair` preserves the earlier pair-fact formulation for comparison.",
            "- `no_constraints` measures the contribution of method-name/arity constraints.",
            "- `dfs_attr` checks whether traversal order changes candidate quality.",
        ]
    )
    (output_dir / "GRAPH_RAG_PAPER_SUITE_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    (output_dir / "suite_records.json").write_text(json.dumps(merged_records, indent=2, ensure_ascii=False), encoding="utf-8")


def discover_suite_records(
    output_dir: Path,
    current_records: Sequence[Dict[str, object]] = (),
) -> List[Dict[str, object]]:
    """Rebuild the top-level suite index from per-variant aggregate files."""

    records: Dict[tuple[str, str, str, str], Dict[str, object]] = {}
    for aggregate_path in sorted(output_dir.glob("*/*/*/*/*_aggregate.json")):
        relative = aggregate_path.relative_to(output_dir)
        project, matrix, mode, variant = relative.parts[:4]
        aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
        records[(mode, project, matrix, variant)] = {
            "mode": mode,
            "project": project,
            "matrix": matrix,
            "variant": variant,
            "aggregate": aggregate,
            "output_dir": str(aggregate_path.parent),
        }

    # 当前运行可能刚刚产出尚未被扫描到的记录；显式合并可保持函数健壮。
    for record in current_records:
        key = (
            str(record["mode"]),
            str(record["project"]),
            str(record["matrix"]),
            str(record["variant"]),
        )
        records[key] = dict(record)
    return [records[key] for key in sorted(records)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", choices=["teammates", "spring"], required=True)
    parser.add_argument("--matrix", choices=["clean9", "clean_all_complexities", "xlarge_clean", "full"], required=True)
    parser.add_argument("--mode", choices=["candidate", "end2end"], required=True)
    parser.add_argument("--variant", action="append", choices=sorted(VARIANTS), default=[])
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-depth", type=int, default=5)
    parser.add_argument("--max-positive-examples", type=int, default=8)
    parser.add_argument("--max-paths-per-example", type=int, default=12)
    parser.add_argument("--max-edges-per-node", type=int, default=80)
    parser.add_argument("--max-candidates", type=int, default=30)
    parser.add_argument("--min-f1", type=float, default=0.8)
    parser.add_argument("--predicate-budget", type=int, default=12)
    parser.add_argument("--bk-slice-depth", type=int, default=1)
    parser.add_argument("--case-timeout", type=int, default=900)
    parser.add_argument("--workers", type=int, default=1, help="Parallel case workers. Use a conservative value for large Spring BKs.")
    parser.add_argument("--resume", action="store_true", help="Reuse existing end-to-end runner_summary.json files.")
    args = parser.parse_args()

    variants = args.variant or ["main_attr_support2"]
    task_dirs = collect_tasks(args.project, args.matrix)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_records: List[Dict[str, object]] = []

    for variant in variants:
        config = VARIANTS[variant]
        variant_dir = args.output_dir / args.project / args.matrix / args.mode / variant
        variant_dir.mkdir(parents=True, exist_ok=True)
        rows: List[Dict[str, object]] = []
        if args.mode == "candidate":
            generator = make_generator(config, args)
            for task_dir in task_dirs:
                row = run_candidate_case(task_dir, generator, args.min_f1)
                rows.append(row)
                print(f"{args.project}/{variant}/candidate/{row['case_id']}: f1={float(row['best_f1']):.3f}")
        else:
            def run_task(task_dir: Path) -> Dict[str, object]:
                case = infer_case(task_dir)
                case_out = variant_dir / "runs" / case["case_id"]
                return run_end2end_case(task_dir, case_out, config, args)

            # executor.map 保留任务顺序，同时并行执行独立 case，便于稳定复现报告。
            with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
                for row in executor.map(run_task, task_dirs):
                    case = infer_case(Path(str(row["task_dir"])))
                    rows.append(row)
                    f1 = float((row.get("metrics") or {}).get("f1", 0.0))
                    suffix = " resumed" if row.get("resumed_existing") else ""
                    print(f"{args.project}/{variant}/end2end/{case['case_id']}: {row.get('status')} f1={f1:.3f}{suffix}")

        write_variant_report(args.mode, args.project, args.matrix, variant, rows, variant_dir)
        aggregate = aggregate_rows(rows, "best_f1" if args.mode == "candidate" else "")
        run_records.append(
            {
                "mode": args.mode,
                "project": args.project,
                "matrix": args.matrix,
                "variant": variant,
                "aggregate": aggregate,
                "output_dir": str(variant_dir),
            }
        )
    write_suite_report(args.output_dir, run_records)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
