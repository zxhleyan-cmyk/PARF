#!/usr/bin/env python3
"""Build the canonical TEAMMATES DTE rerun matrix for the first Agent‑Symbolic Hybrid Rule Learning (AS-HRL) paper.

历史 DTE 矩阵使用 `actual_run/tasks`。最终四路主对比必须与 pure baseline
和 GraphRAG 一样使用 `online_run_v2/tasks`。本脚本从历史 360-case 消融
矩阵中筛选 DTE 主路径，机械替换任务目录和输出目录，生成可独立执行的
60-case 正式补跑矩阵。
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE_MATRIX = (
    ROOT
    / "Rulelearning/output/experiments/20260519_104520__teammates_5_110__updated_nshrl_typed_path"
    / "generated/20260519_104520__teammates_5_110__updated_nshrl_typed_path_matrix_360.json"
)
OLD_TASK_ROOT = "Rulelearning/output/full_experiment_1/actual_run/tasks"
CANONICAL_TASK_ROOT = "Rulelearning/output/full_experiment_1/online_run_v2/tasks"
PRIMARY_METHOD = "nshrl_tm_tp_feedback_heuristic"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment-id", required=True, help="Timestamped experiment directory name.")
    args = parser.parse_args()

    output_root = ROOT / "Rulelearning/output/experiments" / args.experiment_id
    generated_dir = output_root / "generated"
    generated_dir.mkdir(parents=True, exist_ok=True)
    output_matrix = generated_dir / f"{args.experiment_id}_matrix_60.json"

    payload = json.loads(SOURCE_MATRIX.read_text(encoding="utf-8"))
    selected = []
    for source_case in payload["cases"]:
        if source_case.get("method") != PRIMARY_METHOD:
            continue
        case = dict(source_case)
        case["experiment_id"] = args.experiment_id
        case["task_dir"] = str(case["task_dir"]).replace(OLD_TASK_ROOT, CANONICAL_TASK_ROOT)
        case["output_dir"] = (
            f"Rulelearning/output/experiments/{args.experiment_id}/runs/"
            f"feedback_heuristic/{case['case_id']}"
        )
        case["command"] = (
            str(case["command"])
            .replace(OLD_TASK_ROOT, CANONICAL_TASK_ROOT)
            .replace(str(source_case["output_dir"]), case["output_dir"])
        )
        selected.append(case)

    if len(selected) != 60:
        raise SystemExit(f"expected 60 primary DTE cases, got {len(selected)}")

    result = {
        "schema": "nshrl-teammates-canonical-dte-rerun-v1",
        "case_count": len(selected),
        "metadata": {
            "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "purpose": "Canonical TEAMMATES DTE rerun aligned with pure baseline and GraphRAG task directories.",
            "source_matrix": str(SOURCE_MATRIX.relative_to(ROOT)),
            "source_method": PRIMARY_METHOD,
            "task_root": CANONICAL_TASK_ROOT,
            "fixed_json_guide": False,
        },
        "cases": selected,
    }
    output_matrix.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(output_matrix.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
