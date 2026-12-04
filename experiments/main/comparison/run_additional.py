"""Replay the original agent programs and run fact-update experiments."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SUITE = ROOT / "suite"
sys.path.insert(0, str(SUITE / "independent_agent_20260924"))
from evaluate import CELLS, decisions, has_witness, parse_fact, read, score


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(command, output, cwd=ROOT, env=None):
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True, timeout=600)
    output.write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"Command failed; see {output}")


def replay_agent(output):
    records = []
    for name in CELLS:
        cell = ROOT / "data/basic/cells" / name
        archived = ROOT / "records/basic/agent" / name
        work = output / name
        shutil.copytree(cell / "public", work / "public")
        shutil.copy2(archived / "task.json", work / "public/task.json")
        shutil.copy2(archived / "solve.py", work / "solve.py")
        inputs = read(archived / "inputs.json")
        assert digest(work / "solve.py") == inputs["program_sha256"]
        assert digest(archived / "answers.json") == inputs["answers_sha256"]
        assert all(digest(work / "public" / p) == h for p, h in inputs["public_hashes"].items())
        execute([sys.executable, "-B", "solve.py"], work / "execution.log", work)
        rows = read(work / "answers.json")["predictions"]
        expected = read(archived / "answers.json")["predictions"]
        assert sorted(rows, key=lambda r:r["id"]) == sorted(expected, key=lambda r:r["id"])
        assert all(digest(work / "public" / p) == h for p, h in inputs["public_hashes"].items())
        queries = {q["id"]:q for q in read(work / "public/queries.json")}
        metrics = score(read(cell / "private/labels.json"), decisions(rows, queries))
        facts = {(f["predicate"], tuple(f["args"])) for f in read(work / "public/facts.json")}
        citations = supported = 0
        for row in rows:
            cited = {parse_fact(s) for s in row["evidence"]}
            assert cited <= facts
            citations += len(row["evidence"])
            if row["decision"] == "SUPPORTED":
                assert has_witness(name, queries[row["id"]]["args"], cited)
                supported += 1
        records.append(dict(cell=name, metrics=metrics, citations=citations,
                            supported_witnesses=supported, matches_archived_answers=True))
        print(name, metrics, flush=True)
    assert sum(r["metrics"]["correct"] for r in records) == 101
    assert sum(r["citations"] for r in records) == 143
    assert sum(r["supported_witnesses"] for r in records) == 35
    return dict(model_calls=0, correct=101, queries=101, records=records)


def maintenance(output):
    directory = SUITE / "incremental_maintenance_20260924"
    run = output / "execution"
    execute([sys.executable, "-B", str(directory / "run.py"), "--output", str(run)], output / "run.log")
    execute([sys.executable, "-B", str(directory / "verify.py"), "--run", str(run),
             "--output", str(output / "tests")], output / "tests.log")
    summary = read(run / "summary.json")
    previous = read(ROOT / "records/maintenance/dependency_results.json")
    current = read(run / "dependency_results.json")
    fields = ("mode", "version", "rule", "changed_predicates", "recomputed", "metrics",
              "answers_required_to_change", "missed_answer_updates", "stale_proof_errors")
    assert len(previous) == len(current)
    for a, b in zip(previous, current):
        assert all(a[k] == b[k] for k in fields), (a["mode"], a["version"], a["rule"])
    previous = read(ROOT / "records/maintenance/admission_results.json")
    for a, b in zip(previous, summary["admission"]):
        assert a["mode"] == b["mode"] and a["metrics"] == b["metrics"]
    summary["matches_archived_counts"] = True
    return summary


def data_checks(output):
    policy = SUITE / "policy_evolution_20260924"
    execute([sys.executable, "-B", "-m", "unittest", "-v", "test_data"], output / "tests.log", policy)
    execute([sys.executable, "-B", str(policy / "build.py"), "--output", str(output / "policy")], output / "build.log")
    for original in (ROOT / "data/policy_v1/cells").iterdir():
        rebuilt = output / "policy/cells" / original.name
        for folder in ("public", "private"):
            for path in (original / folder).glob("*.json"):
                assert read(path) == read(rebuilt / folder / path.name), path.name
    execute([sys.executable, "-B", str(SUITE / "rule_discovery/build_data.py"),
             "--output", str(output / "basic"), "--seeds", "0"], output / "basic_build.log")
    for original in (ROOT / "data/basic/cells").iterdir():
        rebuilt = output / "basic/cells" / original.name
        for folder in ("public", "private"):
            for path in (original / folder).glob("*.json"):
                assert read(path) == read(rebuilt / folder / path.name), (original.name, path.name)
    return dict(policy_cells=4, basic_cells=3, regenerated_inputs_match=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("agent", "maintenance", "data"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = {"agent":replay_agent, "maintenance":maintenance, "data":data_checks}[args.mode](output)
    (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(args.mode, "PASS")


if __name__ == "__main__":
    main()
