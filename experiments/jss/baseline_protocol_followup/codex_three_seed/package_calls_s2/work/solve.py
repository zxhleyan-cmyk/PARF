#!/usr/bin/env python3
"""Infer package-to-package call support and emit answers.json."""

import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def literal(predicate, *args):
    return f"{predicate}({','.join(args)})"


def load(name):
    with (ROOT / "public" / name).open(encoding="utf-8") as handle:
        return json.load(handle)


def derive_witnesses(facts):
    owners = defaultdict(list)
    packages = defaultdict(list)
    calls = []
    for fact in facts:
        predicate = fact["predicate"]
        args = fact["args"]
        if predicate == "owns":
            class_id, method_id = args
            owners[method_id].append(class_id)
        elif predicate == "inPackage":
            class_id, package_id = args
            packages[class_id].append(package_id)
        elif predicate == "calls":
            calls.append(tuple(args))

    # Keep one stable, lexicographically smallest proof per package pair.
    witnesses = {}
    for caller_method, callee_method in sorted(calls):
        for caller_class in sorted(owners[caller_method]):
            for callee_class in sorted(owners[callee_method]):
                for caller_package in sorted(packages[caller_class]):
                    for callee_package in sorted(packages[callee_class]):
                        key = (caller_package, callee_package)
                        evidence = [
                            literal("inPackage", caller_class, caller_package),
                            literal("owns", caller_class, caller_method),
                            literal("calls", caller_method, callee_method),
                            literal("owns", callee_class, callee_method),
                            literal("inPackage", callee_class, callee_package),
                        ]
                        witnesses.setdefault(key, evidence)
    return witnesses


def main():
    facts = load("facts.json")
    queries = load("queries.json")
    witnesses = derive_witnesses(facts)
    predictions = []
    for query in queries:
        key = tuple(query["args"])
        evidence = witnesses.get(key, [])
        predictions.append({
            "id": query["id"],
            "decision": "SUPPORTED" if evidence else "INCONCLUSIVE",
            "evidence": evidence,
        })
    with (ROOT / "answers.json").open("w", encoding="utf-8") as handle:
        json.dump({"predictions": predictions}, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
