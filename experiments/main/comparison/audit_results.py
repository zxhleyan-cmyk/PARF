"""Recalculate query counts, source selection, and recorded model usage."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "suite/rule_discovery"))
from selection import select_verified


def read(path):
    return json.loads(path.read_text())


def count(rows, labels):
    result = dict(tp=0, fp=0, fn=0, tn=0)
    seen = set()
    for row in rows:
        identifier = row["id"]
        if identifier in seen or identifier not in labels:
            raise ValueError("Duplicate or unknown query: " + identifier)
        seen.add(identifier)
        if row["decision"] not in ("SUPPORTED", "INCONCLUSIVE"):
            raise ValueError("Invalid query status")
        supported = row["decision"] == "SUPPORTED"
        positive = labels[identifier]
        if not isinstance(positive, bool):
            raise ValueError("Invalid label")
        result[("tp" if supported else "fn") if positive else ("fp" if supported else "tn")] += 1
    if seen != set(labels):
        raise ValueError("Missing query predictions")
    return result


def same_counts(actual, expected):
    if any(expected[key] != value for key, value in actual.items()):
        raise ValueError(f"Counts differ: {actual} / {expected}")


def main():
    records = ROOT / "records"
    policy = read(records / "policy/summary.json")
    for cell in policy["cells"]:
        name = cell["cell"]
        directory = records / "policy" / name
        labels = read(ROOT / "data/policy_v1/cells" / name / "private/labels.json")
        predictions = read(directory / "predictions.json")
        actual = count(predictions["rows"], labels)
        same_counts(actual, cell["metrics"])
        selection = select_verified(read(directory / "source_records.json"), 1.0)
        if selection != cell["selection"]:
            raise ValueError("Source selection differs")
        usage = [read(path)["usage"] for path in sorted((directory / "model_calls").glob("*_backend.json"))]
        if len(usage) != cell["usage"]["responses"]:
            raise ValueError("Response count differs")
        for key in ("prompt_tokens", "completion_tokens"):
            if sum(row[key] for row in usage) != cell["usage"][key]:
                raise ValueError("Token count differs")
        checks = [c for row in predictions["rows"] for c in row["proof_checks"]]
        if (not all(c["valid"] for c in checks) or len(checks) != cell["checked_trees"]
                or sum(c["checked_facts"] for c in checks) != cell["checked_facts"]):
            raise ValueError("Proof counts differ")
        print(name, actual, "calls", len(usage), "PASS")
    grouped = defaultdict(list)
    with (records / "basic/independent_agent_queries.csv").open() as stream:
        for row in csv.DictReader(stream):
            grouped[row["cell"]].append(row)
    for cell in read(records / "basic/independent_agent.json")["cells"]:
        rows = grouped[cell["cell"]]
        labels = {r["id"]: r["positive"] == "True" for r in rows}
        same_counts(count(rows, labels), cell["metrics"])
    for row in read(records / "basic/conditions.json")["records"]:
        metrics = row["metrics"]
        if metrics is None:
            if row["status"] != "not_applicable":
                raise ValueError("Unexpected missing score")
            continue
        if (metrics["tp"] + metrics["tn"] != metrics["correct"]
                or sum(metrics[k] for k in ("tp", "fp", "fn", "tn")) != metrics["total"]):
            raise ValueError("Comparison counts differ")
    print("Basic comparisons and policy records: PASS")
    maintenance = defaultdict(lambda: dict(executions=0, correct=0, total=0, missed=0, stale=0))
    for row in read(records / "maintenance/dependency_results.json"):
        if row["version"] == "base":
            continue
        result = maintenance[row["mode"]]
        result["executions"] += row["metrics"]["total"] if row["recomputed"] else 0
        for key in ("correct", "total"):
            result[key] += row["metrics"][key]
        result["missed"] += row["missed_answer_updates"]
        result["stale"] += len(row["stale_proof_errors"])
    for mode, result in maintenance.items():
        print("Maintenance", mode, result)


if __name__ == "__main__":
    main()
