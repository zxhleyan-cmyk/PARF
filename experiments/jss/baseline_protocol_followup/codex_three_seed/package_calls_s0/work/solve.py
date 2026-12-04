#!/usr/bin/env python3
"""Infer and apply the package-to-package relation found in the examples."""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def build_witnesses(facts):
    """Return one five-fact method-call witness for each package pair."""
    class_packages = defaultdict(list)
    method_owners = defaultdict(list)
    calls = []

    for fact in facts:
        predicate = fact["predicate"]
        args = fact["args"]
        if predicate == "inPackage":
            class_packages[args[0]].append(args[1])
        elif predicate == "owns":
            method_owners[args[1]].append(args[0])
        elif predicate == "calls":
            calls.append(tuple(args))

    witnesses = {}
    for source_method, target_method in calls:
        for source_class in method_owners[source_method]:
            for target_class in method_owners[target_method]:
                for source_package in class_packages[source_class]:
                    for target_package in class_packages[target_class]:
                        pair = (source_package, target_package)
                        witnesses.setdefault(
                            pair,
                            [
                                literal("inPackage", source_class, source_package),
                                literal("owns", source_class, source_method),
                                literal("calls", source_method, target_method),
                                literal("owns", target_class, target_method),
                                literal("inPackage", target_class, target_package),
                            ],
                        )
    return witnesses


def solve(facts, queries):
    witnesses = build_witnesses(facts)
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
