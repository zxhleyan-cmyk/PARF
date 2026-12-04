#!/usr/bin/env python3
"""Generate the canonical four-way comparison report for the first Agent‑Symbolic Hybrid Rule Learning (AS-HRL) paper.

The report compares pure Popper, pure LLM, AS-HRL-DTE, and AS-HRL-GraphRAG on
TEAMMATES and Spring. It is read-only with respect to experiment outputs and can
be rerun while the Spring GraphRAG matrix is still in progress.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


ROOT = Path(__file__).resolve().parents[2]

TM_BASE_MATRIX = ROOT / "Rulelearning/output/full_experiment_1/online_run_v2/generated/main_matrix_180.json"
TM_BASE_LOGS = ROOT / "Rulelearning/output/full_experiment_1/online_run_v2/execution_logs/main_matrix_180/case_logs"
TM_DTE_MATRIX = (
    ROOT
    / "Rulelearning/output/experiments/20260531_215804__teammates_5_110__canonical_dte_rerun"
    / "generated/20260531_215804__teammates_5_110__canonical_dte_rerun_matrix_60.json"
)
TM_DTE_LOGS = (
    ROOT
    / "Rulelearning/output/experiments/20260531_215804__teammates_5_110__canonical_dte_rerun"
    / "execution_logs/canonical_dte_60/case_logs"
)
TM_GRAPHRAG_RESULTS = (
    ROOT
    / "Rulelearning/output/graphrag_paper_rerun_20260530_164514"
    / "teammates/full/end2end/main_attr_support2/end2end_results.json"
)

SPRING_BASE = (
    ROOT
    / "Rulelearning/output/experiments/20260517_160509__spring_framework__primary_xlarge_max__popper__qwen35_27b"
)
SPRING_BASE_MATRIX = (
    SPRING_BASE
    / "generated/20260517_160509__spring_framework__primary_144__xlarge_max__popper__qwen3_5_27b_maxctx.json"
)
SPRING_BASE_LOGS = (
    SPRING_BASE
    / "execution_logs/20260517_160509__spring_framework__primary_144__xlarge_max__popper__qwen3_5_27b_maxctx/case_logs"
)
SPRING_DTE_MATRIX = (
    ROOT
    / "Rulelearning/output/experiments/20260518_194919__spring_framework__complete_ablation__typed_path"
    / "generated/20260518_194919__spring_framework__complete_ablation__typed_path_matrix_288.json"
)
SPRING_DTE_LOGS = (
    ROOT
    / "Rulelearning/output/experiments/20260518_194919__spring_framework__complete_ablation__typed_path"
    / "execution_logs/complete_ablation_288/case_logs"
)

EXPECTED = {
    ("TEAMMATES", "pure Popper"): 60,
    ("TEAMMATES", "pure LLM"): 60,
    ("TEAMMATES", "AS-HRL-DTE"): 60,
    ("TEAMMATES", "AS-HRL-GraphRAG"): 60,
    ("Spring Framework", "pure Popper"): 48,
    ("Spring Framework", "pure LLM"): 48,
    ("Spring Framework", "AS-HRL-DTE"): 48,
    ("Spring Framework", "AS-HRL-GraphRAG"): 48,
}


@dataclass
class Row:
    project: str
    method: str
    task_name: str
    complexity: str
    noise_profile: str
    case_id: str
    status: str
    summary_exists: bool
    f1: float
    precision: float
    recall: float
    duration_seconds: float | None
    final_rule: str
    source: str


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--spring-graphrag-root",
        type=Path,
        default=ROOT / "Rulelearning/output/graphrag_paper_rerun_20260531_215804",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "Rulelearning/output/paper1_canonical_four_way_20260531",
    )
    args = parser.parse_args()

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    rows: list[Row] = []
    rows.extend(load_matrix_rows("TEAMMATES", TM_BASE_MATRIX, TM_BASE_LOGS, {"pure_popper": "pure Popper", "pure_llm": "pure LLM"}))
    rows.extend(load_matrix_rows("TEAMMATES", TM_DTE_MATRIX, TM_DTE_LOGS, {"nshrl_tm_tp_feedback_heuristic": "AS-HRL-DTE"}))
    rows.extend(load_graphrag_json_rows("TEAMMATES", TM_GRAPHRAG_RESULTS))
    rows.extend(load_matrix_rows("Spring Framework", SPRING_BASE_MATRIX, SPRING_BASE_LOGS, {"pure_popper": "pure Popper", "pure_llm": "pure LLM"}))
    rows.extend(load_matrix_rows("Spring Framework", SPRING_DTE_MATRIX, SPRING_DTE_LOGS, {"nshrl_tp_feedback_heuristic": "AS-HRL-DTE"}))
    rows.extend(load_spring_graphrag_rows(args.spring_graphrag_root))

    rows.sort(key=lambda row: (row.project, row.method, row.task_name, row.complexity, row.noise_profile))
    write_csv(output_dir / "canonical_four_way_rows.csv", [asdict(row) for row in rows])
    (output_dir / "canonical_four_way_rows.json").write_text(
        json.dumps([asdict(row) for row in rows], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    report = build_report(rows, args.spring_graphrag_root)
    report_path = output_dir / "CANONICAL_FOUR_WAY_COMPARISON_REPORT.md"
    report_path.write_text(report, encoding="utf-8")
    print(report_path.relative_to(ROOT))
    return 0


def load_matrix_rows(project: str, matrix_path: Path, logs_dir: Path, methods: Mapping[str, str]) -> list[Row]:
    payload = json.loads(matrix_path.read_text(encoding="utf-8"))
    rows: list[Row] = []
    for case in payload["cases"]:
        label = methods.get(str(case.get("method")))
        if not label:
            continue
        output_dir = ROOT / str(case["output_dir"])
        summary_path = output_dir / "summary.json"
        summary = read_json(summary_path)
        metrics = summary.get("metrics") or {}
        log_info = parse_case_log(logs_dir / f"{case['case_id']}.log")
        status = str(summary.get("status") or normalize_missing_status(log_info.get("runner_status")))
        rows.append(
            Row(
                project=project,
                method=label,
                task_name=str(case["task_name"]),
                complexity=str(case["complexity"]),
                noise_profile=str(case["noise_profile"]),
                case_id=str(case["case_id"]),
                status=status,
                summary_exists=bool(summary),
                f1=float(metrics.get("f1") or 0.0),
                precision=float(metrics.get("precision") or 0.0),
                recall=float(metrics.get("recall") or 0.0),
                duration_seconds=to_optional_float(log_info.get("duration_seconds")),
                final_rule=str(summary.get("final_rule") or ""),
                source=str(summary_path.relative_to(ROOT)),
            )
        )
    return rows


def load_graphrag_json_rows(project: str, path: Path) -> list[Row]:
    rows: list[Row] = []
    for item in json.loads(path.read_text(encoding="utf-8")):
        rows.append(graphrag_item_to_row(project, item, str(path.relative_to(ROOT))))
    return rows


def load_spring_graphrag_rows(output_root: Path) -> list[Row]:
    runs = output_root / "spring/full/end2end/main_attr_support2/runs"
    rows = []
    for path in sorted(runs.glob("*/runner_summary.json")):
        rows.append(graphrag_item_to_row("Spring Framework", read_json(path), str(path.relative_to(ROOT))))
    return rows


def graphrag_item_to_row(project: str, item: Mapping[str, Any], source: str) -> Row:
    metrics = item.get("metrics") or {}
    noise = str(item.get("noise") or item.get("noise_profile") or "")
    return Row(
        project=project,
        method="AS-HRL-GraphRAG",
        task_name=str(item.get("task_name") or ""),
        complexity=str(item.get("complexity") or ""),
        noise_profile=noise,
        case_id=str(item.get("case_id") or ""),
        status=str(item.get("status") or "missing"),
        summary_exists=True,
        f1=float(metrics.get("f1") or 0.0),
        precision=float(metrics.get("precision") or 0.0),
        recall=float(metrics.get("recall") or 0.0),
        duration_seconds=to_optional_float(item.get("case_elapsed_seconds")),
        final_rule=str(item.get("final_rule") or item.get("best_candidate_rule") or ""),
        source=source,
    )


def build_report(rows: Sequence[Row], spring_graphrag_root: Path) -> str:
    overall = aggregate(rows, ("project", "method"))
    by_task = aggregate(rows, ("project", "method", "task_name"))
    by_noise = aggregate(rows, ("project", "method", "noise_profile"))
    coverage = build_coverage(rows)
    spring_graph = [row for row in rows if row.project == "Spring Framework" and row.method == "AS-HRL-GraphRAG"]
    spring_complete = len(spring_graph) == EXPECTED[("Spring Framework", "AS-HRL-GraphRAG")]

    lines = [
        "# 第一篇 AS-HRL 论文：统一四路主对比补跑报告",
        "",
        "报告标识：`REPORT-20260531-PAPER1-CANONICAL-FOUR-WAY`",
        "",
        f"生成时间：{datetime.now().astimezone().isoformat(timespec='seconds')}。",
        "",
        "## 1. 统计口径",
        "",
        "- 四路方法：pure Popper、pure LLM、AS-HRL-DTE、AS-HRL-GraphRAG。",
        "- F1 均值按全部矩阵 case 计算；无规则、超时和主动拒绝均按 `0` 计入系统级均值。",
        "- 耗时为 runner 记录的单 case 墙钟时间；缺失历史墙钟记录不参与耗时均值。",
        "- `candidate_rejected` 是严格门控主动拒绝，不等同于 timeout 或 runner failure。",
        f"- Spring GraphRAG 输出根目录：`{spring_graphrag_root.relative_to(ROOT)}`。",
        "",
        "## 2. 矩阵覆盖度",
        "",
        markdown_table(coverage),
        "",
        f"Spring GraphRAG full 当前状态：`{'已完成' if spring_complete else '运行中'}`，已落盘 `{len(spring_graph)}/48` cases。",
        "",
        "## 3. 项目级四路对比",
        "",
        markdown_table(overall),
        "",
        "## 4. 任务级结果",
        "",
        markdown_table(by_task),
        "",
        "## 5. 噪声条件结果",
        "",
        markdown_table(by_noise),
        "",
        "## 6. 当前解释",
        "",
        "- TEAMMATES 的 DTE 已使用 `online_run_v2/tasks` 重新执行，解决历史 `actual_run/tasks` 在 xlarge 条件下的口径差异。",
        (
            "- Spring GraphRAG full 已完成 `48/48` cases，当前表格可以作为四路主对比的正式口径。"
            if spring_complete
            else "- Spring GraphRAG full 尚未完成；当前表格只能作为阶段性结果。"
        ),
        "- DTE 是确定性 typed-path 工程基线。GraphRAG 是当前推荐架构，用图证据驱动检索替代全量类型路径枚举。",
        "- 本报告只闭合四路主表。LLM rerank、feedback、Cypher-query LoRA 和 GraphRAG 检索消融应在独立报告中分析。",
        "",
    ]
    return "\n".join(lines)


def aggregate(rows: Sequence[Row], keys: tuple[str, ...]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, ...], list[Row]] = defaultdict(list)
    for row in rows:
        groups[tuple(str(getattr(row, key)) for key in keys)].append(row)
    output = []
    for values, items in sorted(groups.items()):
        status = Counter(item.status for item in items)
        durations = [item.duration_seconds for item in items if item.duration_seconds is not None]
        row = {key: value for key, value in zip(keys, values)}
        row.update(
            {
                "cases": len(items),
                "ok": status["ok"],
                "rejected": status["candidate_rejected"],
                "timeout/fail": sum(status[name] for name in status if "timeout" in name or "fail" in name or name == "missing"),
                "F1>=0.80": sum(item.f1 >= 0.80 for item in items),
                "F1>=0.95": sum(item.f1 >= 0.95 for item in items),
                "mean_F1_all": round(sum(item.f1 for item in items) / len(items), 4),
                "mean_wall_s": round(sum(durations) / len(durations), 3) if durations else "N/A",
            }
        )
        output.append(row)
    return output


def build_coverage(rows: Sequence[Row]) -> list[dict[str, Any]]:
    counts = Counter((row.project, row.method) for row in rows)
    return [
        {
            "project": project,
            "method": method,
            "expected": expected,
            "available": counts[(project, method)],
            "complete": "yes" if counts[(project, method)] == expected else "no",
        }
        for (project, method), expected in EXPECTED.items()
    ]


def parse_case_log(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    result: dict[str, Any] = {}
    status = re.search(r"^# status:\s*(\S+)", text, flags=re.MULTILINE)
    duration = re.search(r"^# duration_seconds:\s*([0-9.]+)", text, flags=re.MULTILINE)
    if status:
        result["runner_status"] = status.group(1)
    if duration:
        result["duration_seconds"] = float(duration.group(1))
    return result


def normalize_missing_status(runner_status: Any) -> str:
    if runner_status in {"timeout", "failed"}:
        return f"{runner_status}_no_summary"
    return "missing"


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def to_optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def write_csv(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    rows = list(rows)
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def markdown_table(rows: Sequence[Mapping[str, Any]]) -> str:
    if not rows:
        return "_No data._"
    keys = list(rows[0])
    lines = ["| " + " | ".join(keys) + " |", "|" + "|".join("---" for _ in keys) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(row.get(key, "")).replace("|", "\\|") for key in keys) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
