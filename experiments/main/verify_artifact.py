#!/usr/bin/env python3
# Check files, paths, and stored metrics, and optionally run examples.
"""Offline verification checks for the PARF anonymous artifact.

The script checks archived data consistency and, optionally, runs lightweight
Python/Java workload smoke tests included in the package. It does not rerun
model calls, full fact extraction, or upstream project builds.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def read_csv(rel: str) -> list[dict[str, str]]:
    path = ROOT / rel
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def require_file(rel: str) -> Path:
    path = ROOT / rel
    if not path.is_file():
        raise AssertionError(f"missing required file: {rel}")
    return path


def check_required_files() -> None:
    required = [
        "../README.md",
        "LICENSE",
        "reproduce.py",
        "check_package.py",
        "data/cases.json",
        "results/rq1_full_parf/rq1_full_para_answer_correctness_summary.csv",
        "results/core/unified_core_summary_by_target_method.csv",
        "results/core/verifier_selected_portfolio_20260629/verifier_selected_summary.csv",
        "results/transfer/cross_project_transfer_by_project_family.csv",
        "results/cross_language/cross_language_transfer_matrix/cross_language_transfer_report.json",
        "app/pkg/dependency_packaging_evidence_summary.csv",
        "app/pkg/java/large_java_package_matrix_rows.csv",
        "app/pkg/ocv_wl/opencv_workload_matrix_rows.csv",
        "app/pkg/ocv_omit/opencv_workload_omission_rows.csv",
    ]
    for rel in required:
        require_file(rel)


def check_path_lengths(limit: int = 180) -> None:
    longest = max((len(str(p.relative_to(ROOT))) for p in ROOT.rglob("*")), default=0)
    if longest > limit:
        raise AssertionError(f"path length {longest} exceeds package limit {limit}")
    print(f"[OK] path length: max relative path = {longest}")


def check_archived_results() -> None:
    rq1 = read_csv("results/rq1_full_parf/rq1_full_para_answer_correctness_summary.csv")
    assert {row["project"] for row in rq1} == {"Spring", "TEAMMATES"}
    assert sum(int(row["test_examples"]) for row in rq1) == 4779
    print("[OK] RQ1 archived answer-correctness summary")

    selected = read_csv("results/core/verifier_selected_portfolio_20260629/verifier_selected_summary.csv")
    assert len(selected) == 4
    assert {row["target"] for row in selected} == {
        "canCallClass",
        "isAllowedToUse",
        "overridesMethod",
        "packageCallDependency",
    }
    print("[OK] RQ3 verifier-selected strategy summary")

    java = read_csv("results/transfer/cross_project_transfer_by_project_family.csv")
    assert len(java) == 24
    false_support = sum(int(float(row["false_supported_negatives"] or 0)) for row in java)
    assert false_support == 0
    print("[OK] RQ4 Java cross-project archived rows")

    report = json.loads(
        require_file(
            "results/cross_language/cross_language_transfer_matrix/cross_language_transfer_report.json"
        ).read_text(encoding="utf-8")
    )
    assert report.get("overall_pass") is True
    print("[OK] RQ4 cross-language archived report")

    pkg = read_csv("app/pkg/dependency_packaging_evidence_summary.csv")
    passed = sum(int(row["passed"]) for row in pkg)
    total = sum(int(row["total"]) for row in pkg)
    assert len(pkg) == 8 and passed == total == 88
    print("[OK] RQ4 dependency-packaging evidence summary")


def run_cmd(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    shown = " ".join(cmd)
    result = subprocess.run(cmd, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    if result.returncode != 0:
        print(result.stdout)
        raise AssertionError(f"command failed: {shown}")
    first_line = result.stdout.strip().splitlines()[0] if result.stdout.strip() else "ok"
    print(f"[OK] {shown}: {first_line}")


# Run the bundled Python and Java workloads.
def run_smoke_tests() -> None:
    apps = sorted((ROOT / "app/pkg/py_para/wl").glob("*/app/app.py"))
    if len(apps) != 4:
        raise AssertionError(f"expected 4 Python workloads, found {len(apps)}")
    for app in apps:
        work = app.parent
        package_dir = work.parent / "package"
        # Copy the environment and set the module search path for this run.
        env = os.environ.copy()
        env.update(PYTHONPATH=str(package_dir), PYTHONDONTWRITEBYTECODE="1")
        run_cmd([sys.executable, str(app)], env=env)

    if shutil.which("java") is None:
        raise AssertionError("Java smoke tests require java on PATH")
    classes = sorted((ROOT / "app/pkg").glob("**/wl/*/cls/App.class"))
    if len(classes) != 10:
        raise AssertionError(f"expected 10 Java workloads, found {len(classes)}")
    for cls in classes:
        run_cmd(["java", "-cp", str(cls.parent), "App"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="also run lightweight Python/Java workload smoke tests")
    args = parser.parse_args()

    check_required_files()
    print("[OK] required files present")
    check_path_lengths()
    check_archived_results()
    if args.smoke:
        run_smoke_tests()
    print("[OK] artifact verification completed")


if __name__ == "__main__":
    main()
