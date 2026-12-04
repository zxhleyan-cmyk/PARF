#!/usr/bin/env python3
"""Infer package-to-package support from an inter-class method-call path."""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def solve(facts, queries):
    by_predicate = defaultdict(list)
    for fact in facts:
        by_predicate[fact["predicate"]].append(tuple(fact["args"]))

    package_of = {class_id: package_id for class_id, package_id in by_predicate["inPackage"]}
    owner_of = {method_id: class_id for class_id, method_id in by_predicate["owns"]}

    # Each entry is one reusable witness for the package pair. Sorting makes
    # selection deterministic if several call paths support the same pair.
    witnesses = {}
    for caller_method, callee_method in sorted(by_predicate["calls"]):
        caller_class = owner_of.get(caller_method)
        callee_class = owner_of.get(callee_method)
        if caller_class is None or callee_class is None:
            continue
        source_package = package_of.get(caller_class)
        target_package = package_of.get(callee_class)
        if source_package is None or target_package is None:
            continue
        witnesses.setdefault(
            (source_package, target_package),
            [
                literal("inPackage", caller_class, source_package),
                literal("owns", caller_class, caller_method),
                literal("calls", caller_method, callee_method),
                literal("owns", callee_class, callee_method),
                literal("inPackage", callee_class, target_package),
            ],
        )

    predictions = []
    for query in queries:
        evidence = witnesses.get(tuple(query["args"]), [])
        predictions.append(
            {
                "id": query["id"],
                "decision": "SUPPORTED" if evidence else "INCONCLUSIVE",
                "evidence": evidence,
            }
        )
    return {"predictions": predictions}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--facts", default="public/facts.json")
    parser.add_argument("--queries", default="public/queries.json")
    parser.add_argument("--output", default="answers.json")
    args = parser.parse_args()

    facts = json.loads(Path(args.facts).read_text())
    queries = json.loads(Path(args.queries).read_text())
    result = solve(facts, queries)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
