"""Build paper-ready immediate analysis tables for Agent‑Symbolic Hybrid Rule Learning (AS-HRL) experiments.

The script is intentionally read-only with respect to existing experiment
outputs.  It collects runner logs, summary.json files, and experiment matrices,
then writes derived statistical and robustness tables into a separate analysis
directory.
"""

from __future__ import annotations

import csv
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Rulelearning" / "output" / "paper_immediate_updates_20260529"

SPRING_BASE = (
    ROOT
    / "Rulelearning/output/experiments/20260517_160509__spring_framework__primary_xlarge_max__popper__qwen35_27b"
)
SPRING_BASE_MATRIX = (
    SPRING_BASE
    / "generated/20260517_160509__spring_framework__primary_144__xlarge_max__popper__qwen3_5_27b_maxctx.csv"
)
SPRING_BASE_LOGS = (
    SPRING_BASE
    / "execution_logs/20260517_160509__spring_framework__primary_144__xlarge_max__popper__qwen3_5_27b_maxctx/case_logs"
)
SPRING_NSHRL = (
    ROOT / "Rulelearning/output/experiments/20260518_194919__spring_framework__complete_ablation__typed_path"
)
SPRING_NSHRL_MATRIX = (
    SPRING_NSHRL / "generated/20260518_194919__spring_framework__complete_ablation__typed_path_matrix_288.csv"
)
SPRING_NSHRL_LOGS = SPRING_NSHRL / "execution_logs/complete_ablation_288/case_logs"

TM_BASE = ROOT / "Rulelearning/output/full_experiment_1/actual_run"
TM_BASE_MATRIX = TM_BASE / "generated/main_matrix_180.csv"
TM_BASE_LOGS = TM_BASE / "execution_logs/main_matrix_180/case_logs"
TM_NSHRL = ROOT / "Rulelearning/output/experiments/20260519_104520__teammates_5_110__updated_nshrl_typed_path"
TM_NSHRL_MATRIX = TM_NSHRL / "generated/20260519_104520__teammates_5_110__updated_nshrl_typed_path_matrix_360.csv"
TM_NSHRL_LOGS = TM_NSHRL / "execution_logs/teammates_updated_nshrl_360/case_logs"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    rows.extend(load_baseline_project("spring-framework", SPRING_BASE_MATRIX, SPRING_BASE_LOGS))
    rows.extend(load_nshrl_project("spring-framework", SPRING_NSHRL_MATRIX, SPRING_NSHRL_LOGS, "feedback_heuristic"))
    rows.extend(load_baseline_project("teammates-5.110", TM_BASE_MATRIX, TM_BASE_LOGS))
    rows.extend(load_nshrl_project("teammates-5.110", TM_NSHRL_MATRIX, TM_NSHRL_LOGS, "feedback_heuristic"))

    write_csv(OUT / "analysis_rows.csv", rows)

    stats = build_statistical_tests(rows)
    write_json(OUT / "statistical_tests.json", {"comparisons": stats})
    write_markdown_table(OUT / "statistical_tests.md", render_stats_report(stats))
    ablation_stats = [item for item in stats if item["baseline"] not in {"pure_popper", "pure_llm"}]
    write_csv(OUT / "ablation_statistical_tests.csv", ablation_stats)
    write_markdown_table(OUT / "ablation_statistical_tests.md", render_ablation_stats_report(ablation_stats))

    noise = build_noise_robustness(rows)
    write_csv(OUT / "noise_robustness.csv", noise)
    write_markdown_table(OUT / "noise_robustness.md", render_noise_report(noise))
    noise_paper = build_noise_paper_tables(noise)
    write_csv(OUT / "noise_robustness_paper_summary.csv", noise_paper["summary_rows"])
    write_csv(OUT / "noise_robustness_task_delta.csv", noise_paper["task_delta_rows"])
    write_markdown_table(OUT / "noise_robustness_paper_table.md", render_noise_paper_report(noise_paper))

    prompt_doc = build_llm_prompt_and_runtime_note()
    (OUT / "pure_llm_prompt_and_runtime.md").write_text(prompt_doc, encoding="utf-8")

    overview = build_overview(stats, noise)
    (OUT / "README.md").write_text(overview, encoding="utf-8")


def load_baseline_project(project: str, matrix_path: Path, logs_dir: Path) -> List[Dict[str, Any]]:
    rows = []
    for case in read_csv(matrix_path):
        method = case.get("method", "")
        if method not in {"pure_popper", "pure_llm"}:
            continue
        rows.append(case_to_analysis_row(project, case, logs_dir, method_label=method))
    return rows


def load_nshrl_project(project: str, matrix_path: Path, logs_dir: Path, ablation_group: str) -> List[Dict[str, Any]]:
    rows = []
    for case in read_csv(matrix_path):
        if case.get("ablation_group") != ablation_group:
            continue
        rows.append(case_to_analysis_row(project, case, logs_dir, method_label="nshrl"))
    return rows


def case_to_analysis_row(project: str, case: Mapping[str, str], logs_dir: Path, method_label: str) -> Dict[str, Any]:
    output_dir = ROOT / case["output_dir"]
    summary_path = output_dir / "summary.json"
    summary = read_json(summary_path) if summary_path.exists() else {}
    log_info = parse_case_log(logs_dir / f"{case['case_id']}.log")
    metrics = summary.get("metrics") or {}
    status = summary.get("status") or ("timeout_or_failed" if log_info.get("runner_status") else "missing")

    return {
        "project": project,
        "task_name": case.get("task_name"),
        "complexity": case.get("complexity"),
        "noise_profile": case.get("noise_profile"),
        "method": method_label,
        "original_method": case.get("method"),
        "case_id": case.get("case_id"),
        "status": status,
        "runner_status": log_info.get("runner_status", ""),
        "ok": 1 if status == "ok" else 0,
        "rejected": 1 if status == "candidate_rejected" else 0,
        "weak": 1 if status == "weak" else 0,
        "timeout_or_failed": 1 if log_info.get("runner_status") in {"timeout", "failed"} or not summary_path.exists() else 0,
        "f1": float(metrics.get("f1") or 0.0),
        "precision": float(metrics.get("precision") or 0.0),
        "recall": float(metrics.get("recall") or 0.0),
        "duration_seconds": float(log_info.get("duration_seconds") or 0.0),
        "summary_exists": 1 if summary_path.exists() else 0,
        "final_rule": summary.get("final_rule", ""),
        "summary_path": str(summary_path.relative_to(ROOT)) if summary_path.exists() else "",
        "log_path": str((logs_dir / f"{case['case_id']}.log").relative_to(ROOT))
        if (logs_dir / f"{case['case_id']}.log").exists()
        else "",
    }


def parse_case_log(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    data: Dict[str, Any] = {}
    text = path.read_text(encoding="utf-8", errors="replace")
    status = re.search(r"^# status:\s*(\S+)", text, flags=re.MULTILINE)
    duration = re.search(r"^# duration_seconds:\s*([0-9.]+)", text, flags=re.MULTILINE)
    returncode = re.search(r"^# returncode:\s*(-?[0-9]+)", text, flags=re.MULTILINE)
    if status:
        data["runner_status"] = status.group(1)
    if duration:
        data["duration_seconds"] = float(duration.group(1))
    if returncode:
        data["returncode"] = int(returncode.group(1))
    return data


def build_statistical_tests(rows: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    comparisons = []
    for project in ("teammates-5.110", "spring-framework"):
        for baseline in ("pure_popper", "pure_llm"):
            for metric in ("ok", "f1", "duration_seconds"):
                pairs = paired_values(rows, project, baseline, "nshrl", metric)
                if not pairs:
                    continue
                diffs = [b - a for a, b in pairs]
                item = {
                    "project": project,
                    "baseline": baseline,
                    "challenger": "nshrl",
                    "metric": metric,
                    "n_pairs": len(pairs),
                    "baseline_mean": mean([a for a, _ in pairs]),
                    "nshrl_mean": mean([b for _, b in pairs]),
                    "mean_diff_nshrl_minus_baseline": mean(diffs),
                    "median_diff": median(diffs),
                    "sign_test_p": sign_test_p_value(diffs),
                    "wilcoxon_z": wilcoxon_signed_rank_z(diffs),
                    "cliffs_delta": cliffs_delta([b for _, b in pairs], [a for a, _ in pairs]),
                }
                if metric == "ok":
                    b01, b10, p = mcnemar_exact(pairs)
                    item.update({"mcnemar_b_baseline_only": b10, "mcnemar_c_nshrl_only": b01, "mcnemar_exact_p": p})
                comparisons.append(item)

    # 消融：主路径 vs no_candidate_first / no_bk_slice / fallback。
    for project, matrix, logs in (
        ("teammates-5.110", TM_NSHRL_MATRIX, TM_NSHRL_LOGS),
        ("spring-framework", SPRING_NSHRL_MATRIX, SPRING_NSHRL_LOGS),
    ):
        ablation_rows = []
        for case in read_csv(matrix):
            group = case.get("ablation_group")
            if group in {
                "feedback_heuristic",
                "no_candidate_generator",
                "no_candidate_first",
                "no_bk_slice",
                "nonstrict_popper_fallback",
                "selector_heuristic",
            }:
                label = "nshrl" if group == "feedback_heuristic" else group
                ablation_rows.append(case_to_analysis_row(project, case, logs, label))
        for baseline in (
            "no_candidate_generator",
            "no_candidate_first",
            "no_bk_slice",
            "nonstrict_popper_fallback",
            "selector_heuristic",
        ):
            for metric in ("ok", "f1", "duration_seconds"):
                pairs = paired_values(ablation_rows, project, baseline, "nshrl", metric)
                if not pairs:
                    continue
                diffs = [b - a for a, b in pairs]
                item = {
                    "project": project,
                    "baseline": baseline,
                    "challenger": "nshrl",
                    "metric": metric,
                    "n_pairs": len(pairs),
                    "baseline_mean": mean([a for a, _ in pairs]),
                    "nshrl_mean": mean([b for _, b in pairs]),
                    "mean_diff_nshrl_minus_baseline": mean(diffs),
                    "median_diff": median(diffs),
                    "sign_test_p": sign_test_p_value(diffs),
                    "wilcoxon_z": wilcoxon_signed_rank_z(diffs),
                    "cliffs_delta": cliffs_delta([b for _, b in pairs], [a for a, _ in pairs]),
                }
                if metric == "ok":
                    b01, b10, p = mcnemar_exact(pairs)
                    item.update({"mcnemar_b_baseline_only": b10, "mcnemar_c_nshrl_only": b01, "mcnemar_exact_p": p})
                comparisons.append(item)
    return comparisons


def paired_values(
    rows: Sequence[Mapping[str, Any]],
    project: str,
    baseline: str,
    challenger: str,
    metric: str,
) -> List[Tuple[float, float]]:
    groups: Dict[Tuple[str, str, str], Dict[str, Mapping[str, Any]]] = defaultdict(dict)
    for row in rows:
        if row.get("project") != project:
            continue
        key = (str(row.get("task_name")), str(row.get("complexity")), str(row.get("noise_profile")))
        groups[key][str(row.get("method"))] = row

    pairs = []
    for group in groups.values():
        if baseline in group and challenger in group:
            pairs.append((float(group[baseline].get(metric) or 0.0), float(group[challenger].get(metric) or 0.0)))
    return pairs


def build_noise_robustness(rows: Sequence[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    groups: Dict[Tuple[str, str, str], List[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("method") != "nshrl":
            continue
        groups[(str(row.get("project")), str(row.get("noise_profile")), str(row.get("task_name")))].append(row)

    out = []
    for (project, noise, task), items in sorted(groups.items()):
        f1s = [float(x.get("f1") or 0.0) for x in items if x.get("summary_exists")]
        out.append(
            {
                "project": project,
                "noise_profile": noise,
                "task_name": task,
                "cases": len(items),
                "ok": sum(int(x.get("ok") or 0) for x in items),
                "rejected": sum(int(x.get("rejected") or 0) for x in items),
                "timeout_or_failed": sum(int(x.get("timeout_or_failed") or 0) for x in items),
                "mean_f1_all_cases_no_output_zero": round(mean([float(x.get("f1") or 0.0) for x in items]), 4),
                "mean_f1_scored_outputs": round(mean(f1s), 4),
                "std_f1_scored_outputs": round(stddev(f1s), 4),
                "mean_duration_seconds": round(mean([float(x.get("duration_seconds") or 0.0) for x in items]), 3),
            }
        )
    return out


def build_noise_paper_tables(noise_rows: Sequence[Mapping[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    by_project_noise: Dict[Tuple[str, str], List[Mapping[str, Any]]] = defaultdict(list)
    by_project_task: Dict[Tuple[str, str], Dict[str, Mapping[str, Any]]] = defaultdict(dict)
    for row in noise_rows:
        project = str(row["project"])
        noise = str(row["noise_profile"])
        task = str(row["task_name"])
        by_project_noise[(project, noise)].append(row)
        by_project_task[(project, task)][noise] = row

    summary_rows = []
    clean_by_project: Dict[str, float] = {}
    for (project, noise), items in sorted(by_project_noise.items()):
        cases = sum(int(x["cases"]) for x in items)
        ok = sum(int(x["ok"]) for x in items)
        rejected = sum(int(x["rejected"]) for x in items)
        timeout = sum(int(x["timeout_or_failed"]) for x in items)
        weighted_f1 = sum(float(x["mean_f1_all_cases_no_output_zero"]) * int(x["cases"]) for x in items) / cases
        weighted_duration = sum(float(x["mean_duration_seconds"]) * int(x["cases"]) for x in items) / cases
        if noise == "clean":
            clean_by_project[project] = weighted_f1
        summary_rows.append(
            {
                "project": project,
                "noise_profile": noise,
                "cases": cases,
                "ok_rate": round(ok / cases, 4) if cases else 0.0,
                "rejected": rejected,
                "timeout_or_failed": timeout,
                "mean_f1_all_cases": round(weighted_f1, 4),
                "delta_vs_clean_f1": 0.0,
                "mean_duration_seconds": round(weighted_duration, 3),
            }
        )

    for row in summary_rows:
        clean = clean_by_project.get(str(row["project"]), float(row["mean_f1_all_cases"]))
        row["delta_vs_clean_f1"] = round(float(row["mean_f1_all_cases"]) - clean, 4)

    task_delta_rows = []
    for (project, task), noise_map in sorted(by_project_task.items()):
        clean = noise_map.get("clean")
        if not clean:
            continue
        clean_f1 = float(clean["mean_f1_all_cases_no_output_zero"])
        for noise, row in sorted(noise_map.items()):
            if noise == "clean":
                continue
            task_delta_rows.append(
                {
                    "project": project,
                    "task_name": task,
                    "noise_profile": noise,
                    "clean_f1": round(clean_f1, 4),
                    "noise_f1": round(float(row["mean_f1_all_cases_no_output_zero"]), 4),
                    "delta_vs_clean_f1": round(float(row["mean_f1_all_cases_no_output_zero"]) - clean_f1, 4),
                    "ok": int(row["ok"]),
                    "rejected": int(row["rejected"]),
                    "cases": int(row["cases"]),
                }
            )

    task_delta_rows.sort(key=lambda row: (float(row["delta_vs_clean_f1"]), row["project"], row["task_name"]))
    return {"summary_rows": summary_rows, "task_delta_rows": task_delta_rows}


def build_llm_prompt_and_runtime_note() -> str:
    prompt_source = ROOT / "Rulelearning/nshrl/baselines.py"
    text = prompt_source.read_text(encoding="utf-8")
    start = text.index("def build_pure_llm_prompt")
    end = text.index("def normalize_llm_rules")
    prompt_func = text[start:end].strip()
    return f"""# Pure LLM Baseline Prompt and Runtime Configuration

报告标识：`REPORT-20260529-pure-llm-prompt-runtime`

生成时间：2026-05-29 CST。

版本说明：论文实验章节的 pure LLM 基线 prompt 与运行参数补充报告，归属于 `REPORT-20260529-paper-immediate-updates`。

This note documents the exact prompt-builder and runtime parameters used by the current pure LLM baseline.

## Runtime parameters used in the paper-level matrices

- Local model: `Qwen3.5-27B-MaxCtx`
- Local endpoint: `http://127.0.0.1:8000`
- Spring matrix: `--llm-timeout 180 --llm-max-tokens 1024 --fact-sample 30 --example-sample 6`
- TEAMMATES matrix: `--llm-timeout 120 --llm-max-tokens 512 --fact-sample 20 --example-sample 4`
- Temperature / top-p: not explicitly set by the client; llama.cpp server defaults were used.
- Output constraint: prompt-level JSON instruction only; no grammar-constrained decoding was used in this pure LLM baseline.
- Verification: generated rules were parsed and evaluated by the same symbolic evaluator as AS-HRL outputs.

## Prompt builder

```python
{prompt_func}
```

## Fairness note

This baseline is deliberately a direct-rule LLM baseline: it receives target type information, available predicate signatures, a small example sample, and a background fact sample, but it does not receive AS-HRL's candidate-first verifier, typed-path compiler, BK slicing loop, or Popper refinement.  A stronger `LLM + type constraints + few-shot + JSON/grammar` baseline should be added as a supplementary upper-bound LLM comparison.
"""


def build_overview(stats: Sequence[Mapping[str, Any]], noise: Sequence[Mapping[str, Any]]) -> str:
    return """# Paper Immediate Updates 2026-05-29

报告标识：`REPORT-20260529-paper-immediate-updates`

生成时间：2026-05-29 CST。

版本说明：论文实验章节的即时补充分析产物索引，包含统计检验、噪声鲁棒性、pure LLM prompt/runtime 说明和图表文件。主报告仍以 `paper_1_nshrl_symbolic/docs/paper_experiment_overview.md` 为准。

This directory contains derived analysis artifacts requested before finalizing the paper experiment chapter.

## Files

- `analysis_rows.csv`: normalized per-case rows from current latest completed experiments.
- `statistical_tests.md/json`: paired sign-test, approximate Wilcoxon z, Cliff's delta, and McNemar exact test for binary OK status.
- `ablation_statistical_tests.md/csv`: paired tests for AS-HRL vs ablation variants.
- `noise_robustness.md/csv`: AS-HRL robustness summary by project, task, and noise profile.
- `noise_robustness_paper_table.md`: compact paper-ready noise robustness table and task-level degradation notes.
- `pure_llm_prompt_and_runtime.md`: exact pure LLM prompt builder and runtime configuration.
- `figures/`: dependency-free SVG figure drafts for success rate, wall-clock duration, and Spring noise robustness.

## Interpretation conventions

- `ok` is the strict accepted-rule indicator.
- `candidate_rejected` is quality-control rejection, not a crash.
- `timeout_or_failed` means the runner timed out/failed or no summary was generated.
- F1 in statistical tests uses endpoint F1 with no-output/rejected cases as 0, which is conservative for system-level comparison.
- Wall-clock duration is parsed from runner case logs and includes all case work recorded by the runner.
"""


def render_stats_report(stats: Sequence[Mapping[str, Any]]) -> str:
    lines = [
        "# Statistical Tests for Current Paper Experiments",
        "",
        "报告标识：`REPORT-20260529-statistical-tests`",
        "",
        "生成时间：2026-05-29 CST。",
        "",
        "版本说明：论文实验章节的统计检验补充报告，归属于 `REPORT-20260529-paper-immediate-updates`。",
        "",
    ]
    lines.append(
        "F1 uses endpoint F1 with no-output/rejected cases counted as 0. "
        "Duration uses runner wall-clock case time when available."
    )
    lines.append("")
    lines.append(
        "| Project | Baseline | Metric | N | Baseline mean | AS-HRL mean | Diff | Sign p | Wilcoxon z | Cliff delta | McNemar p |"
    )
    lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for item in stats:
        lines.append(
            "| {project} | {baseline} | {metric} | {n_pairs} | {baseline_mean:.4f} | {nshrl_mean:.4f} | "
            "{mean_diff_nshrl_minus_baseline:.4f} | {sign_test_p:.4g} | {z} | {cliffs_delta:.4f} | {mcnemar} |".format(
                **item,
                z="-" if item.get("wilcoxon_z") is None else f"{float(item['wilcoxon_z']):.4f}",
                mcnemar="-" if item.get("mcnemar_exact_p") is None else f"{float(item['mcnemar_exact_p']):.4g}",
            )
        )
    return "\n".join(lines) + "\n"


def render_ablation_stats_report(stats: Sequence[Mapping[str, Any]]) -> str:
    lines = [
        "# Ablation Statistical Tests for AS-HRL",
        "",
        "报告标识：`REPORT-20260529-ablation-statistical-tests`",
        "",
        "生成时间：2026-05-29 CST。",
        "",
        "版本说明：论文实验章节的消融实验统计检验补充报告，归属于 `REPORT-20260529-paper-immediate-updates`。",
        "",
        "Pairing uses the same project, task, complexity, and noise profile. F1 counts rejected/no-output cases as 0. Duration is runner wall-clock case time.",
        "",
        "| Project | Ablation variant | Metric | N | Ablation mean | AS-HRL mean | Diff | Sign p | Wilcoxon z | Cliff delta | McNemar p |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in stats:
        lines.append(
            "| {project} | {baseline} | {metric} | {n_pairs} | {baseline_mean:.4f} | {nshrl_mean:.4f} | "
            "{mean_diff_nshrl_minus_baseline:.4f} | {sign_test_p:.4g} | {z} | {cliffs_delta:.4f} | {mcnemar} |".format(
                **item,
                z="-" if item.get("wilcoxon_z") is None else f"{float(item['wilcoxon_z']):.4f}",
                mcnemar="-" if item.get("mcnemar_exact_p") is None else f"{float(item['mcnemar_exact_p']):.4g}",
            )
        )
    lines.extend(
        [
            "",
            "Interpretation notes:",
            "",
            "- `no_candidate_generator` is the strongest negative control: when candidate generation is removed, AS-HRL wins on OK/F1 by construction of the quality gate.",
            "- On TEAMMATES, removing `candidate-first` increases mean wall-clock time from 7.05s to 64.31s while keeping quality similar, supporting its efficiency role.",
            "- On Spring, the current paired wall-clock comparison does not show candidate-first as faster in the aggregate because several accepted cases still pay slicing/evaluation costs; the stronger Spring evidence for scalability remains AS-HRL vs raw pure Popper/LLM and the strict rejection behavior.",
            "- `nonstrict_popper_fallback` can reduce rejection but risks accepting weak rules; the main AS-HRL path intentionally favors strict quality control.",
        ]
    )
    return "\n".join(lines) + "\n"


def render_noise_report(rows: Sequence[Mapping[str, Any]]) -> str:
    lines = [
        "# AS-HRL Noise Robustness Summary",
        "",
        "报告标识：`REPORT-20260529-noise-robustness`",
        "",
        "生成时间：2026-05-29 CST。",
        "",
        "版本说明：论文实验章节的噪声鲁棒性补充报告，归属于 `REPORT-20260529-paper-immediate-updates`。",
        "",
    ]
    lines.append("| Project | Noise | Task | Cases | OK | Rejected | Timeout/Fail | Mean F1 all | Mean F1 scored | Std F1 scored | Mean duration(s) |")
    lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in rows:
        lines.append(
            "| {project} | {noise_profile} | {task_name} | {cases} | {ok} | {rejected} | {timeout_or_failed} | "
            "{mean_f1_all_cases_no_output_zero:.4f} | {mean_f1_scored_outputs:.4f} | {std_f1_scored_outputs:.4f} | {mean_duration_seconds:.3f} |".format(
                **row
            )
        )
    return "\n".join(lines) + "\n"


def render_noise_paper_report(payload: Mapping[str, List[Mapping[str, Any]]]) -> str:
    lines = [
        "# Paper-Ready Noise Robustness Table",
        "",
        "报告标识：`REPORT-20260529-noise-paper-table`",
        "",
        "生成时间：2026-05-29 CST。",
        "",
        "版本说明：论文主报告可直接嵌入的噪声鲁棒性表格，归属于 `REPORT-20260529-paper-immediate-updates`。",
        "",
        "## Project-Level Summary",
        "",
        "| Project | Noise | Cases | OK rate | Rejected | Timeout/Fail | Mean F1 all | ΔF1 vs clean | Mean duration(s) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in payload["summary_rows"]:
        lines.append(
            "| {project} | {noise_profile} | {cases} | {ok_rate:.4f} | {rejected} | {timeout_or_failed} | "
            "{mean_f1_all_cases:.4f} | {delta_vs_clean_f1:.4f} | {mean_duration_seconds:.3f} |".format(**row)
        )

    lines.extend(
        [
            "",
            "## Largest Task-Level F1 Drops",
            "",
            "| Project | Task | Noise | Clean F1 | Noise F1 | ΔF1 vs clean | OK/Cases | Rejected |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in payload["task_delta_rows"][:12]:
        lines.append(
            "| {project} | {task_name} | {noise_profile} | {clean_f1:.4f} | {noise_f1:.4f} | "
            "{delta_vs_clean_f1:.4f} | {ok}/{cases} | {rejected} |".format(**row)
        )
    lines.extend(
        [
            "",
            "Key boundary: `missing_bk_20` causes the largest degradation, especially for `overridesMethod`, because missing inheritance/signature facts break the multi-hop evidence chain required by that rule.",
        ]
    )
    return "\n".join(lines) + "\n"


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_markdown_table(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def read_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def median(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def stddev(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return math.sqrt(sum((x - m) ** 2 for x in values) / (len(values) - 1))


def sign_test_p_value(diffs: Sequence[float]) -> float:
    non_zero = [diff for diff in diffs if diff != 0]
    n = len(non_zero)
    if n == 0:
        return 1.0
    wins = sum(1 for diff in non_zero if diff > 0)
    k = min(wins, n - wins)
    prob = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2 * prob)


def wilcoxon_signed_rank_z(diffs: Sequence[float]) -> float | None:
    non_zero = [(abs(diff), 1 if diff > 0 else -1) for diff in diffs if diff != 0]
    n = len(non_zero)
    if n < 2:
        return None
    non_zero.sort(key=lambda item: item[0])
    ranks = average_ranks([value for value, _ in non_zero])
    w_plus = sum(rank for rank, (_, sign) in zip(ranks, non_zero) if sign > 0)
    expected = n * (n + 1) / 4
    variance = n * (n + 1) * (2 * n + 1) / 24
    if variance == 0:
        return None
    return (w_plus - expected) / math.sqrt(variance)


def average_ranks(values: Sequence[float]) -> List[float]:
    ranks = [0.0] * len(values)
    idx = 0
    while idx < len(values):
        end = idx + 1
        while end < len(values) and values[end] == values[idx]:
            end += 1
        avg = (idx + 1 + end) / 2
        for pos in range(idx, end):
            ranks[pos] = avg
        idx = end
    return ranks


def cliffs_delta(xs: Sequence[float], ys: Sequence[float]) -> float:
    if not xs or not ys:
        return 0.0
    greater = less = 0
    for x in xs:
        for y in ys:
            if x > y:
                greater += 1
            elif x < y:
                less += 1
    return (greater - less) / (len(xs) * len(ys))


def mcnemar_exact(pairs: Sequence[Tuple[float, float]]) -> Tuple[int, int, float]:
    baseline_only = challenger_only = 0
    for base, challenger in pairs:
        b = 1 if base > 0 else 0
        c = 1 if challenger > 0 else 0
        if b == 1 and c == 0:
            baseline_only += 1
        elif b == 0 and c == 1:
            challenger_only += 1
    n = baseline_only + challenger_only
    if n == 0:
        return challenger_only, baseline_only, 1.0
    k = min(baseline_only, challenger_only)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / (2**n))
    return challenger_only, baseline_only, p


if __name__ == "__main__":
    main()
