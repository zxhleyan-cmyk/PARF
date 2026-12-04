"""Run ILP backends on Agent‑Symbolic Hybrid Rule Learning (AS-HRL) sliced Spring tasks.

This experiment answers a narrower question than the pure backend comparison:
if Aleph/ILASP/Metagol receive the same predicate-pruned, example-neighborhood
BK produced inside AS-HRL, can they learn representative Spring rules?
"""

from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Rulelearning.nshrl.ilp_backends import (
    run_pure_aleph_baseline,
    run_pure_ilasp_baseline,
    run_pure_metagol_baseline,
)


OUT = ROOT / "Rulelearning/output/ilp_backend_sliced_compare/20260529__spring_sliced_mid_clean"
SPRING_NSHRL_RUNS = (
    ROOT / "Rulelearning/output/experiments/20260518_194919__spring_framework__complete_ablation__typed_path/runs"
)


TASKS = [
    {
        "task_id": "canCallClass_mid_clean",
        "task_name": "canCallClass",
        "source_case": "canCallClass__mid__clean__nshrl_tp_feedback_heuristic",
        "task_dir": SPRING_NSHRL_RUNS
        / "feedback_heuristic/canCallClass__mid__clean__nshrl_tp_feedback_heuristic/round_1/popper_task",
    },
    {
        "task_id": "overridesMethod_mid_clean",
        "task_name": "overridesMethod",
        "source_case": "overridesMethod__mid__clean__nshrl_tp_feedback_heuristic",
        "task_dir": SPRING_NSHRL_RUNS
        / "feedback_heuristic/overridesMethod__mid__clean__nshrl_tp_feedback_heuristic/round_1/popper_task",
    },
]


BACKENDS: Dict[str, Callable[..., Dict[str, Any]]] = {
    "aleph": run_pure_aleph_baseline,
    "ilasp": run_pure_ilasp_baseline,
    "metagol": run_pure_metagol_baseline,
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows: List[Dict[str, Any]] = []
    timeout = 180
    for task in TASKS:
        task_dir = Path(task["task_dir"])
        if not task_dir.exists():
            raise FileNotFoundError(task_dir)
        for backend, runner in BACKENDS.items():
            case_id = f"{task['task_id']}__sliced_{backend}"
            output_dir = OUT / "runs" / case_id
            started = time.perf_counter()
            error = ""
            try:
                if backend == "ilasp":
                    result = runner(
                        task_dir=str(task_dir),
                        output_dir=str(output_dir),
                        timeout=timeout,
                        min_f1=0.5,
                        max_body_literals=None,
                    )
                else:
                    result = runner(
                        task_dir=str(task_dir),
                        output_dir=str(output_dir),
                        timeout=timeout,
                        min_f1=0.5,
                    )
            except Exception as exc:  # keep the matrix robust and report errors.
                result = {"status": "failed", "metrics": {}, "final_rule": "", "method": f"sliced_{backend}"}
                error = repr(exc)
            elapsed = time.perf_counter() - started
            metrics = result.get("metrics") or {}
            rows.append(
                {
                    "case_id": case_id,
                    "task_name": task["task_name"],
                    "source_case": task["source_case"],
                    "backend": backend,
                    "task_dir": str(task_dir.relative_to(ROOT)),
                    "bk_lines": count_lines(task_dir / "bk.pl"),
                    "bias_lines": count_lines(task_dir / "bias.pl"),
                    "exs_lines": count_lines(task_dir / "exs.pl"),
                    "status": result.get("status", "failed"),
                    "precision": metrics.get("precision", ""),
                    "recall": metrics.get("recall", ""),
                    "f1": metrics.get("f1", ""),
                    "duration_seconds": round(elapsed, 3),
                    "final_rule": result.get("final_rule", ""),
                    "error": error,
                    "summary_path": str((output_dir / "summary.json").relative_to(ROOT))
                    if (output_dir / "summary.json").exists()
                    else "",
                }
            )
            write_outputs(rows)
    write_report(rows)


def count_lines(path: Path) -> int:
    return sum(1 for _ in path.open(encoding="utf-8"))


def write_outputs(rows: List[Dict[str, Any]]) -> None:
    (OUT / "results.json").write_text(json.dumps({"rows": rows}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if rows:
        with (OUT / "results.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


def write_report(rows: List[Dict[str, Any]]) -> None:
    lines = ["# AS-HRL Sliced BK + ILP Backend Comparison", ""]
    lines.append(
        "This experiment feeds AS-HRL-generated sliced Popper tasks to Aleph, ILASP, and Metagol. "
        "It is a backend-generality smoke test, not a replacement for the main AS-HRL results."
    )
    lines.append("")
    lines.append("| Task | Backend | BK lines | Status | F1 | Duration(s) | Rule |")
    lines.append("| --- | --- | ---: | --- | ---: | ---: | --- |")
    for row in rows:
        f1 = row["f1"] if row["f1"] != "" else "-"
        rule = str(row["final_rule"]).replace("|", "\\|") or "-"
        lines.append(
            f"| {row['task_name']} | {row['backend']} | {row['bk_lines']} | {row['status']} | "
            f"{f1} | {row['duration_seconds']} | `{rule}` |"
        )
    lines.append("")
    lines.append("## Interpretation")
    lines.append("")
    lines.append(
        "- If a backend succeeds here but failed on raw Spring BK, the difference quantifies the value of AS-HRL slicing."
    )
    lines.append(
        "- If a backend still times out or emits weak rules, the result shows that predicate/BK pruning alone is insufficient for that backend without backend-specific bias."
    )
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
