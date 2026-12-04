#!/usr/bin/env python3
"""Archive local tests, source hashes and release checks; no account usage."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from evaluate import ROOT, CELLS, hashes, read


def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    snapshot = output / "harness"
    snapshot.mkdir()
    for script in sorted(ROOT.glob("*.py")):
        shutil.copy2(script, snapshot / script.name)
    shutil.copy2(ROOT.parent / "frontier_codeql_20260924/run_frontier.py", snapshot / "run_frontier.py")
    test = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(ROOT),
                           "-p", "test_evaluate.py", "-v"], text=True, capture_output=True)
    (output / "tests.log").write_text(test.stdout + test.stderr)
    summary = read(ROOT / "analysis/v1/summary.json")
    replays = {cell: read(ROOT / "replays" / cell / "summary.json") for cell in CELLS}
    files = [p for p in ROOT.rglob("*") if p.is_file() and not p.is_relative_to(output)]
    auth_files = [str(p.relative_to(ROOT)) for p in files if p.name in ("auth.json", ".env")]
    secret_files = []
    credential_pattern = re.compile(r"sk-[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}")
    for path in files:
        if path.suffix in (".json", ".jsonl", ".py", ".md", ".txt", ".log"):
            if credential_pattern.search(path.read_text(errors="replace")):
                secret_files.append(str(path.relative_to(ROOT)))
    checks = dict(unit_tests_passed=test.returncode == 0,
        three_completed_runs=len(summary["cells"]) == 3 and all(not c.get("execution_failure") for c in summary["cells"]),
        isolated_public_inputs=all(c.get("input_audit", {}).get("only_six_public_files") for c in summary["cells"]),
        public_inputs_unchanged=all(c["process"]["inputs_unchanged"] for c in summary["cells"]),
        same_public_inputs_as_previous_agent=all(c.get("input_audit", {}).get("identical_to_shared_tool_agent") for c in summary["cells"]),
        no_auth_files=not auth_files, no_obvious_credential_values=not secret_files,
        no_model_replay_matches=all(r["returncode"] == 0 and r["inputs_unchanged"] and
                                   r["exact_predictions_and_evidence_match"] for r in replays.values()))
    result = dict(checks=checks, auth_files=auth_files, possible_credential_files=secret_files,
        source_hashes=hashes(snapshot), data_and_output_hashes={
            str(p.relative_to(ROOT)): __import__("hashlib").sha256(p.read_bytes()).hexdigest() for p in files},
        caveat="Transport network is shared; audit commands separately. Integrity checks are not proof of comparative superiority.")
    (output / "summary.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(checks, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    raise SystemExit(verify(parser.parse_args().output.resolve()))
