"""Check copied files, Python syntax, and selected offline unit tests."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tests", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "MANIFEST.json").read_text())
    errors = []
    for entry in manifest["files"]:
        path = ROOT / entry["path"]
        if not path.is_file():
            errors.append("Missing: " + entry["path"])
        elif hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            errors.append("Changed: " + entry["path"])
    python_files = list(ROOT.rglob("*.py"))
    for path in python_files:
        try:
            ast.parse(path.read_bytes(), filename=str(path))
        except SyntaxError as error:
            errors.append(str(error))
    print(f"Copied files: {len(manifest['files'])}; Python syntax checks: {len(python_files)}")
    if errors:
        print("\n".join(errors))
        return 1
    print("File hashes and Python syntax: PASS")
    if not args.tests:
        return 0
    tests = [
        ("independent_agent_20260924", ["test_evaluate"]),
        ("policy_evolution_20260924", ["test_analysis", "test_data"]),
        ("incremental_maintenance_20260924", ["test_experiment.MechanismTests"]),
        ("frontier_codeql_20260924", ["test_pilot.ScoringTests"]),
        ("two_conditions_20260924", ["test_conditions.ConditionTests." + name for name in [
            "test_not_applicable_is_not_zero", "test_duplicate_predictions_rejected",
            "test_invalid_status_rejected", "test_given_rules_and_policy_scope",
            "test_evaluator_has_no_parf_import"]]),
    ]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
               PARF_CORE_ROOT=str(ROOT / "core"),
               PYTHONPATH=str(ROOT / "suite/src"))
    core = subprocess.run([sys.executable, "-B", str(ROOT / "core/tests/test_unary_candidates.py")],
                          env=env, capture_output=True, text=True, timeout=120)
    results = [dict(directory="core/tests", returncode=core.returncode,
                    stdout=core.stdout, stderr=core.stderr)]
    print("core/tests:", "PASS" if core.returncode == 0 else "FAIL")
    for directory, names in tests:
        # Separate processes prevent similarly named test modules from colliding.
        command = [sys.executable, "-B", "-m", "unittest", "-v", *names]
        result = subprocess.run(command, cwd=ROOT / "suite" / directory,
                                env=env, capture_output=True, text=True, timeout=120)
        results.append(dict(directory=directory, tests=names, returncode=result.returncode,
                            stdout=result.stdout, stderr=result.stderr))
        print(f"{directory}: {'PASS' if result.returncode == 0 else 'FAIL'}")
        if result.returncode:
            print(result.stderr)
    output = dict(python=sys.version, file_hashes_passed=True,
                  scope="Offline evaluator and candidate-generation unit tests; no model, Java build, or full experiment execution.",
                  groups=results)
    (ROOT / "LOCAL_CHECK.json").write_text(json.dumps(output, indent=2) + "\n")
    return int(any(r["returncode"] for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
