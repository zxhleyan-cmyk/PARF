#!/usr/bin/env python3
"""Offline scoring only: no PARF imports, model calls, or feedback to the agent."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
CELLS = ("class_calls_s0", "package_calls_s0", "policy_exemptions_s0")
PUBLIC_FILES = {"task.json", "facts.json", "fact_provenance.json", "entities.json",
                "train.json", "queries.json"}

# Reference conjunctions are used after delivery, never mounted in agent workspaces.
PATTERNS = {
    "class_calls_s0": [("owns", ("X", "M")), ("calls", ("M", "N")), ("owns", ("Y", "N"))],
    "package_calls_s0": [("inPackage", ("C", "X")), ("owns", ("C", "M")),
        ("calls", ("M", "N")), ("owns", ("D", "N")), ("inPackage", ("D", "Y"))],
    "policy_exemptions_s0": [("apiClass", ("X",)), ("internalUtilityClass", ("Y",)),
        ("edgeFrom", ("E", "X")), ("edgeTo", ("E", "Y")), ("notExempt", ("E",))],
}


def read(path):
    return json.loads(path.read_text())


def hashes(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def decisions(rows, expected):
    # Require exactly one valid decision for every requested query.
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("Missing or extra predictions")
    result = {}
    for row in rows:
        if row["id"] in result or row["id"] not in expected:
            raise ValueError("Duplicate or unknown query ID")
        if row["decision"] not in ("SUPPORTED", "INCONCLUSIVE"):
            raise ValueError("Invalid decision")
        if not isinstance(row.get("evidence"), list) or not all(isinstance(f, str) for f in row["evidence"]):
            raise ValueError("Evidence must be a list of fact literals")
        result[row["id"]] = row["decision"]
    return result


def score(labels, predictions):
    if set(labels) != set(predictions):
        raise ValueError("Query IDs differ")
    tp = sum(labels[k] and predictions[k] == "SUPPORTED" for k in labels)
    fp = sum(not labels[k] and predictions[k] == "SUPPORTED" for k in labels)
    fn = sum(labels[k] and predictions[k] == "INCONCLUSIVE" for k in labels)
    tn = sum(not labels[k] and predictions[k] == "INCONCLUSIVE" for k in labels)
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, correct=tp+tn, total=len(labels),
                precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None, accuracy=(tp+tn)/len(labels))


def parse_fact(text):
    match = re.fullmatch(r"\s*([a-zA-Z][a-zA-Z0-9_]*)\(([^()]*)\)\.?\s*", text)
    if not match:
        raise ValueError("Invalid fact literal")
    return match[1], tuple(arg.strip() for arg in match[2].split(","))


def has_witness(name, args, cited):
    # Shared variable bindings must agree across all cited relation steps.
    def match(index, bindings):
        if index == len(PATTERNS[name]):
            return True
        predicate, variables = PATTERNS[name][index]
        for p, values in cited:
            if p != predicate or len(values) != len(variables):
                continue
            next_binding = dict(bindings)
            for var, value in zip(variables, values):
                if var in next_binding and next_binding[var] != value:
                    break
                next_binding[var] = value
            else:
                if match(index+1, next_binding):
                    return True
        return False
    return match(0, dict(X=args[0], Y=args[1]))


def delivered(work):
    text = (work / "final.txt").read_text().strip()
    if text.startswith("```json") and text.endswith("```"):
        text = text[7:-3].strip()
    final = json.loads(text)
    if set(final) == {"predictions_file"}:
        path = (work / final["predictions_file"]).resolve()
        if not path.is_relative_to(work.resolve()):
            raise ValueError("Answers outside workspace")
        final = read(path)
    return final["predictions"]


def evaluate(output):
    output.mkdir(parents=True, exist_ok=False)
    prior = {c["cell"]: c for c in read(ROOT.parent / "frontier_codeql_20260924/analysis/v2/summary.json")["cells"]}
    records, query_rows = [], []
    for name in CELLS:
        run = ROOT / "runs" / name
        work = run / "work"
        source = ROOT.parent / "rule_discovery/data/v1/cells" / name
        status = read(run / "status.json")
        record = dict(cell=name, process=status)
        if status["returncode"] or status["timed_out"]:
            record["execution_failure"] = True
            records.append(record)
            continue
        frozen = read(run / "input_hashes.json")
        current = hashes(work)
        expected_paths = {"public/" + f for f in PUBLIC_FILES}
        if set(frozen) != expected_paths or any(current.get(p) != h for p, h in frozen.items()):
            raise ValueError("Unexpected initial files or mutated inputs")
        if hashes(source / "public") != read(run / "source_public_hashes.json"):
            raise ValueError("Source inputs changed")
        previous = ROOT.parent / "frontier_codeql_20260924/runs" / name / "work/public"
        if hashes(previous) != hashes(work / "public"):
            raise ValueError("Inputs differ from shared-tool baseline")
        labels = read(source / "private/labels.json")
        queries = {q["id"]: q for q in read(work / "public/queries.json")}
        rows = delivered(work)
        predictions = decisions(rows, queries)
        record["metrics"] = score(labels, predictions)
        record["input_audit"] = dict(only_six_public_files=True, unchanged=True,
                                     identical_to_shared_tool_agent=True,
                                     parf_code_or_helpers_mounted=False)
        facts = {(f["predicate"], tuple(f["args"])) for f in read(work / "public/facts.json")}
        evidence_rows = []
        for row in rows:
            malformed, cited = [], set()
            for literal in row["evidence"]:
                try:
                    cited.add(parse_fact(literal))
                except ValueError:
                    malformed.append(literal)
            absent = sorted(cited-facts)
            valid = not malformed and not absent and has_witness(name, queries[row["id"]]["args"], cited)
            evidence_rows.append(dict(id=row["id"], cited=len(row["evidence"]),
                malformed=malformed, absent=absent,
                reference_witness_present=valid if row["decision"] == "SUPPORTED" else None))
            query_rows.append(dict(cell=name, id=row["id"], positive=labels[row["id"]],
                decision=row["decision"], correct=labels[row["id"]] == (row["decision"] == "SUPPORTED"),
                reference_witness_present=valid if row["decision"] == "SUPPORTED" else ""))
        record["evidence"] = dict(citations=sum(r["cited"] for r in evidence_rows),
            malformed=sum(len(r["malformed"]) for r in evidence_rows),
            nonexistent=sum(len(r["absent"]) for r in evidence_rows),
            supported_with_reference_witness=sum(r["reference_witness_present"] is True for r in evidence_rows),
            supported_without_reference_witness=sum(r["reference_witness_present"] is False for r in evidence_rows),
            scope="Offline existence and ground conjunction check, not an agent-generated formal proof tree")
        (output / (name + "_evidence.json")).write_text(json.dumps(evidence_rows, indent=2)+"\n")
        record["archived_comparisons"] = {
            ("shared_tool_agent" if arm == "agent" else arm): dict(metrics=data["metrics"],
                mode="Archived; not rerun in this round") for arm, data in prior[name]["arms"].items()}
        events = [json.loads(line) for line in (run / "events.jsonl").read_text().splitlines()]
        tool_events = [e["item"] for e in events if e.get("type") == "item.completed"
                       and e.get("item", {}).get("type") in ("command_execution", "file_change")]
        (output / (name + "_tools.json")).write_text(json.dumps(tool_events, indent=2)+"\n")
        records.append(record)
    usage = {k: sum(u.get(k, 0) for r in records for u in r["process"]["reported_usage"])
             for k in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")}
    summary = dict(cells=records, reported_tokens=usage,
                   note="No model calls or PARF imports in evaluator; outcomes never fed back to agent")
    (output / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    if query_rows:
        with (output / "per_query.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(query_rows[0]))
            writer.writeheader()
            writer.writerows(query_rows)
    for r in records:
        print(r["cell"], r.get("metrics", {"execution_failure": True}), r.get("evidence"))
    print("Reported tokens:", usage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    evaluate(parser.parse_args().output.resolve())
