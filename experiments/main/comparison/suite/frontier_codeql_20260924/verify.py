#!/usr/bin/env python3
"""Local-only final integrity check; never invokes a model."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from run_codeql import ROOT, logged, hashes, save

p = argparse.ArgumentParser()
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
out = a.output.resolve()
out.mkdir(parents=True, exist_ok=False)
logged([sys.executable, "-B", "-m", "unittest", "discover", "-s", ROOT,
        "-p", "test_pilot.py", "-v"], ROOT, out / "tests", timeout=300)
report = json.loads((ROOT / "analysis/v2/summary.json").read_text())
checks = {}
checks["three_complete_tasks"] = len(report["cells"]) == 3
checks["unchanged_agent_inputs"] = all(c["arms"]["agent"]["process"]["inputs_unchanged"] for c in report["cells"])
checks["matching_agent_replay"] = all(any(r["all_delivered_decisions_match"] and not r["labels_loaded"]
    for r in c["arms"]["agent"]["matching_replays"]) for c in report["cells"])
checks["no_nonexistent_citations"] = all(not c["arms"]["agent"]["nonexistent_citations"] for c in report["cells"])
checks["no_auth_files"] = not any(p.name in ("auth.json", ".env", "credentials.json") for p in ROOT.rglob("*") if p.is_file())
patterns = [re.compile(rb'"(?:access_token|refresh_token|OPENAI_API_KEY)"\s*:\s*"[A-Za-z0-9_.-]{30,}"'),
            re.compile(rb'\bsk-(?:proj-)?[A-Za-z0-9_-]{40,}')]
suspect = []
for file in ROOT.rglob("*"):
    if file.is_file() and file.suffix in (".json", ".jsonl", ".log", ".txt", ".md"):
        if any(pattern.search(file.read_bytes()) for pattern in patterns):
            suspect.append(str(file.relative_to(ROOT)))
checks["no_obvious_credential_values"] = not suspect
checks["frozen_query_sources_unchanged"] = True
for manifest in (ROOT / "codeql").glob("*/query_hashes.json"):
    expected = json.loads(manifest.read_text())
    actual = hashes(manifest.parent / "queries")
    checks["frozen_query_sources_unchanged"] &= all(actual.get(k) == v for k, v in expected.items())
tool = json.loads((ROOT / "TOOL_MANIFEST.json").read_text())["codeql"]
archive = Path(tool["installed_at"]).parent.parent / "codeql-bundle-java-linux64.tar.zst"
with archive.open("rb") as f:
    checks["official_codeql_sha256"] = hashlib.file_digest(f, "sha256").hexdigest() == tool["sha256"]
snapshot = out / "harness"
snapshot.mkdir()
for file in ROOT.glob("*.py"):
    shutil.copy2(file, snapshot / file.name)
shutil.copy2(ROOT / "ExtractExemptions.java", snapshot / "ExtractExemptions.java")
shutil.copytree(ROOT / "queries", snapshot / "queries")
save(out / "harness_hashes.json", hashes(snapshot))
save(out / "summary.json", dict(checks=checks, passed=all(checks.values()),
     suspected_credentials_files=suspect, models_called=False,
     scope="13 tests, immutable inputs, saved proof replay, source queries, binary integrity, credential scan"))
print(json.dumps(checks, indent=2))
raise SystemExit(0 if all(checks.values()) else 1)
