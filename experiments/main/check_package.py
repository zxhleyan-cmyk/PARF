#!/usr/bin/env python3
# Check result rows and compile and run examples in a temporary directory.
from __future__ import annotations

import argparse
import csv
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_results():
    # Recompute project means and compare them with the stored summaries.
    detail = rows("results/rq1_full_parf/rq1_full_para_answer_correctness_detail.csv")
    summary = rows("results/rq1_full_parf/rq1_full_para_answer_correctness_summary.csv")
    metrics = ["supported_precision", "supported_recall", "negative_non_support",
               "positive_abstention", "accuracy"]
    for total in summary:
        group = [r for r in detail if r["project"] == total["project"]]
        check(len(group) == int(total["cases"]), "RQ1 case count")
        check(sum(int(r["test_examples"]) for r in group) == int(total["test_examples"]), "RQ1 query count")
        check(sum(int(r["admitted"]) for r in group) == int(total["admitted_cases"]), "RQ1 admission count")
        for metric in metrics:
            mean = sum(float(r[metric]) for r in group) / len(group)
            check(math.isclose(mean, float(total["mean_" + metric]), abs_tol=1e-9), "RQ1 " + metric)

    java = rows("results/transfer/cross_project_transfer_by_project_family.csv")
    check(sum(int(r["runs"]) for r in java) == 72, "Java runs")
    check(sum(int(r["valid_runs"]) for r in java) == 70, "Java completed runs")
    check(sum(int(r["false_supported_negatives"]) for r in java) == 0, "Java false support")

    # Recompute cross-language counts from individual records and check project totals.
    report = json.loads((ROOT / "results/cross_language/cross_language_transfer_matrix/cross_language_transfer_report.json").read_text())
    for total in report["project_summary_rows"]:
        group = [r for r in report["rows"] if r["project"] == total["project"]]
        positives = [r for r in group if r["expected"] == "SUPPORTED"]
        negatives = [r for r in group if r["expected"] != "SUPPORTED"]
        check(len(group) == total["queries"], "cross-language queries")
        check(len(positives) == total["positive_total"], "cross-language positives")
        check(len(negatives) == total["negative_total"], "cross-language negatives")
        check(sum(r["status"] == "SUPPORTED" for r in positives) == total["supported_positive"], "cross-language support")
        check(sum(r["status"] == "SUPPORTED" for r in negatives) == total["false_supported_negative"], "cross-language false support")
        check(all(r["pass"] == (r["status"] == r["expected"]) for r in group), "cross-language pass flags")

    package = rows("app/pkg/java/large_java_package_matrix_rows.csv")
    check(len(package) == 5 and all(r["overall_ok"] == "True" for r in package), "Java package workloads")
    check(sum(int(r["omission_cases"]) for r in package) == 49, "Java omission count")
    check(sum(int(r["omission_necessity_supported"]) for r in package) == 49, "Java omission checks")
    ocv = rows("app/pkg/ocv_wl/opencv_workload_matrix_rows.csv")
    omitted = rows("app/pkg/ocv_omit/opencv_workload_omission_rows.csv")
    check(len(ocv) == 4 and all(r["overall_ok"] == "True" for r in ocv), "OpenCV workloads")
    check(len(omitted) == 10 and all(r["necessity_supported"] == "True" for r in omitted), "OpenCV omission checks")
    return {"rq1_queries": sum(int(r["test_examples"]) for r in summary),
            "java_runs": 72, "java_completed": 70, "cross_language_queries": len(report["rows"]),
            "packaging_workloads": 9, "packaging_omissions": 59}


def run(command, cwd, env=None):
    completed = subprocess.run(command, cwd=cwd, env=env, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    return completed.returncode, completed.stdout


def check_workloads():
    python_apps = sorted((ROOT / "app/pkg/py_para/wl").glob("*/app/app.py"))
    negative_apps = sorted((ROOT / "app/pkg/py_para/omit").glob("*/*/app/app.py"))
    java_apps = sorted((ROOT / "app/pkg").glob("**/wl/*/src/App.java"))
    check(len(python_apps) == 4 and len(negative_apps) == 6 and len(java_apps) == 10, "workload files missing")
    check(shutil.which("javac") and shutil.which("java"), "JDK required: javac and java")
    records = []
    with tempfile.TemporaryDirectory(prefix="parf-check-") as directory:
        work = Path(directory)
        for app in python_apps + negative_apps:
            env = os.environ.copy()
            env.update(PYTHONPATH=str(app.parent.parent / "package"), PYTHONDONTWRITEBYTECODE="1")
            code, output = run([sys.executable, str(app)], work, env)
            negative = app in negative_apps
            # Expect an import error for the removed para module.
            expected_error = "ModuleNotFoundError: No module named 'para." in output
            passed = (code != 0 and expected_error) if negative else code == 0
            records.append({"file": str(app.relative_to(ROOT)), "type": "python_omission" if negative else "python",
                            "passed": passed, "returncode": code, "output": output.replace(str(ROOT), "<artifact>")})
        for index, app in enumerate(java_apps):
            output_dir = work / str(index)
            output_dir.mkdir()
            library = app.parent.parent / "cls"
            # Put the freshly compiled App.class first on the classpath.
            code, output = run(["javac", "-encoding", "UTF-8", "-cp", str(library), "-d", str(output_dir), str(app)], work)
            if code == 0:
                code, runtime = run(["java", "-cp", os.pathsep.join([str(output_dir), str(library)]), "App"], work)
                output += runtime
            records.append({"file": str(app.relative_to(ROOT)), "type": "java_app_compile_run", "passed": code == 0,
                            "returncode": code, "output": output.replace(str(ROOT), "<artifact>").replace(str(work), "<temp>")})
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="编译、运行 Python 和 Java 示例")
    parser.add_argument("--output", type=Path, help="保存 JSON 检查结果")
    args = parser.parse_args()
    report = {"environment": {"python": sys.version.split()[0]}, "data_checks": check_results()}
    if args.run:
        report["workloads"] = check_workloads()
    report["passed"] = all(r["passed"] for r in report.get("workloads", []))
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"data_checks": report["data_checks"], "workloads": len(report.get("workloads", [])),
                      "passed": report["passed"]}, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
